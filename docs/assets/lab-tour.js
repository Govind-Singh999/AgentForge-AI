import { tours } from './tour-copy.js';
import { createGuide } from './guide/player.js';

// The labels match the English headings visitors see on the site.
const chapters = [
  ['portfolio-overview','Govind AI Labs'],
  ['nexus-showcase','NEXUS demos'],
  ['workforce-showcase','Workforce'],
  ['expert-hub-showcase','ExpertHub'],
  ['services-showcase','AI services'],
  ['network','Research network'],
  ['global-search','Catalogue search'],
  ['latest-insights','Research blog'],
  ['credentials','Research identity'],
  ['projects','Projects'],
  ['directory','Repositories'],
  ['evidence','Evidence & terms']
];

const baseLanguage = locale => locale.toLowerCase().split(/[-_]/)[0];

// Extra device languages are offered only when a local translation pack is already installed.
async function addDeviceLanguages(menu, speech) {
  if (!window.Translator?.availability || !Intl.DisplayNames) return;
  const known = new Set(Array.from(menu.options, item => baseLanguage(item.value)));
  const candidates = [...navigator.languages, ...(speech?.getVoices() || []).map(voice => voice.lang)];
  for (const locale of candidates) {
    const code = baseLanguage(locale);
    if (!code || known.has(code) || !/^[a-z]{2,3}$/.test(code)) continue;
    known.add(code);
    try {
      const availability = await Translator.availability({sourceLanguage:'en',targetLanguage:code});
      if (availability !== 'available') continue;
      const label = new Intl.DisplayNames([code], {type:'language'}).of(code);
      menu.add(new Option(label + ' · Auto', locale.replace('_','-')));
    } catch { /* Unsupported language pair. */ }
  }
}

async function translateCopy(code) {
  const translator = await Translator.create({sourceLanguage:'en',targetLanguage:code});
  try {
    const copy = {controls:[],lines:[]};
    for (const key of ['controls','lines']) {
      for (const line of tours.en[key]) copy[key].push(await translator.translate(line));
    }
    return copy;
  } finally {
    translator.destroy();
  }
}

export function createTour({lang, rankVoices, voiceChoice}) {
  const get = id => document.getElementById(id);
  const panel = get('lab-tour'), caption = get('tour-caption');
  const portrait = get('guide-size');
  const guide = createGuide(portrait);
  const topic = get('tour-topic'), language = get('tour-language');
  const back = get('tour-back'), next = get('tour-next'), play = get('tour-play');
  const voice = get('tour-voice'), exit = get('tour-close');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const synth = window.speechSynthesis;
  const nativeSpeech = Boolean(synth && window.SpeechSynthesisUtterance);
  const recorded = () => locale === 'en-US' && typeof Audio !== 'undefined' && !voiceChoice.value;
  const canSpeak = () => nativeSpeech || recorded();
  const targets = chapters.map(([id]) => get(id));
  const last = chapters.length-1;
  let index = 0, generation = 0, speaker, timeout, origin, locale, copy;
  let paused = false, sound = true, textOnly = false, translating = false;
  let rememberedLanguage;
  for (const [i, [,title]] of chapters.entries()) {
    topic.add(new Option((i+1) + ' / ' + chapters.length + ' · ' + title, i));
  }
  for (const item of lang.options) {
    if (tours[baseLanguage(item.value)]) language.add(new Option(item.text, item.value));
  }
  addDeviceLanguages(language,synth);

  function bestLocale(preference) {
    const supported = Array.from(language.options, item => item.value);
    for (const tag of [preference,rememberedLanguage,...navigator.languages]) {
      if (!tag || !tours[baseLanguage(tag)]) continue;
      if (supported.includes(tag)) return tag;
      const match = supported.find(item => baseLanguage(item) === baseLanguage(tag));
      if (match) return match;
    }
    return 'en-US';
  }

  function updateControls() {
    const [prev, stop, resume, forward, finish, on, off, unavailable, closeText] = copy.controls;
    back.textContent = prev;
    back.disabled = index === 0 || translating;
    next.textContent = index === last ? finish : forward;
    play.textContent = paused ? resume : stop;
    voice.textContent = textOnly ? unavailable : sound ? on : off;
    voice.setAttribute('aria-pressed',String(sound && !textOnly));
    voice.disabled = !canSpeak() || translating;
    exit.setAttribute('aria-label',closeText);
    topic.disabled = play.disabled = next.disabled = translating;
    document.body.style.setProperty('--tour-height',(panel.offsetHeight + 34) + 'px');
  }

  function cancelStep() {
    generation++;
    clearTimeout(timeout);
    panel.removeAttribute('data-speaking');
    guide.stop();
    if (speaker) {
      speaker.onstart = speaker.onend = speaker.onerror = speaker.onboundary = speaker.onpause = speaker.onresume = null;
      speaker = null;
      synth.cancel();
    }
  }

  function schedule(delay) {
    clearTimeout(timeout);
    if (paused || panel.hidden || index === last) return;
    timeout = setTimeout(() => display(index+1), delay);
  }

  function narrate() {
    if (paused || panel.hidden) return;
    const line = copy.lines[index];
    const readingTime = Math.max(7600,Math.min(20000,line.length * 84));
    if (!sound || !canSpeak()) return schedule(readingTime);
    const token = generation;
    function useCaptions() {
      if (generation !== token) return;
      cancelStep();
      textOnly = true;
      updateControls();
      schedule(readingTime);
    }
    function started() {
      if (generation !== token) return;
      if (textOnly) {
        textOnly = false;
        updateControls();
      }
      panel.setAttribute('data-speaking','');
      clearTimeout(timeout);
      timeout = setTimeout(useCaptions,45000);
    }
    function ended() {
      if (generation !== token) return;
      clearTimeout(timeout);
      guide.stop();
      panel.removeAttribute('data-speaking');
      speaker = null;
      schedule(1700);
    }
    function native() {
      if (generation !== token) return;
      clearTimeout(timeout);
      if (!nativeSpeech) return useCaptions();
      const utterance = new SpeechSynthesisUtterance(line);
      utterance.lang = locale;
      const voices = synth.getVoices();
      const choices = rankVoices(voices,locale);
      const preferred = choices.find(v => v.voiceURI === voiceChoice.value)
        || choices.find(v => /female|samantha|ava\b|zira|jenny|aria\b|neerja|swara|kalpana|susan|sara\b|heera|karen|helena|kyoko|monica|paulina|petra\b|yuna\b/i.test(v.name))
        || choices[0];
      if (preferred) utterance.voice = preferred;
      utterance.rate = .97;
      if (voices.length && !preferred) return useCaptions();
      speaker = utterance;
      utterance.onstart = utterance.onresume = () => {
        if (generation !== token) return;
        guide.speak(utterance);
        started();
      };
      utterance.onboundary = event => {
        if (generation === token) guide.word(event);
      };
      utterance.onpause = () => {
        if (generation === token) guide.stop();
      };
      utterance.onend = ended;
      utterance.onerror = useCaptions;
      timeout = setTimeout(useCaptions,5000);
      try { synth.speak(utterance); } catch { useCaptions(); }
    }
    if (recorded()) {
      timeout = setTimeout(() => { guide.stop(); native(); },5500);
      if (guide.play(index,line,{start:started,end:ended,fail:native})) return;
    }
    native();
  }

  function display(position, move = true) {
    cancelStep();
    targets[index].classList.remove('tour-focus');
    index = position;
    topic.selectedIndex = index;
    targets[index].classList.add('tour-focus');
    caption.textContent = copy.lines[index];
    panel.scrollTop = 0;
    updateControls();
    if (move) {
      const top = window.scrollY + targets[index].getBoundingClientRect().top - 16;
      window.scrollTo({top,behavior:reduced.matches?'instant':'smooth'});
    }
    narrate();
  }

  async function chooseLanguage(tag) {
    cancelStep();
    const code = baseLanguage(tag);
    const token = generation;
    translating = !tours[code];
    if (translating) {
      updateControls();
      caption.textContent = 'Preparing the tour in ' + language.selectedOptions[0].text + '…';
      try { tours[code] = await translateCopy(code); }
      catch {
        if (generation !== token) return;
        language.value = locale;
        translating = false;
        updateControls();
        caption.textContent = 'Translation unavailable. Please select another language.';
        return;
      }
      if (generation !== token) return;
    }
    translating = false;
    language.value = locale = rememberedLanguage = tag;
    caption.lang = tag;
    copy = tours[code];
    textOnly = !canSpeak();
    display(index,false);
  }

  function start(trigger, requested, withSound) {
    if (!panel.hidden) return;
    origin = trigger;
    locale = bestLocale(requested);
    language.value = locale;
    copy = tours[baseLanguage(locale)];
    caption.lang = locale;
    sound = withSound;
    textOnly = !canSpeak();
    paused = translating = false;
    document.body.classList.add('touring');
    panel.hidden = false;
    guide.show();
    display(0);
    topic.focus({preventScroll:true});
  }

  function close() {
    if (panel.hidden) return;
    cancelStep();
    guide.hide();
    panel.hidden = true;
    panel.removeAttribute('data-large');
    portrait.setAttribute('aria-pressed','false');
    targets[index].classList.remove('tour-focus');
    document.body.classList.remove('touring');
    document.body.style.removeProperty('--tour-height');
    origin.focus({preventScroll:true});
  }

  function pause() {
    cancelStep();
    paused = true;
    updateControls();
  }
  portrait.addEventListener('click', () => {
    const large = panel.toggleAttribute('data-large');
    portrait.setAttribute('aria-pressed',String(large));
    panel.scrollTop = 0;
    updateControls();
  });
  back.addEventListener('click', () => display(index-1));
  next.addEventListener('click', () => index === last ? close() : display(index+1));
  topic.addEventListener('change', () => display(topic.selectedIndex));
  language.addEventListener('change', () => chooseLanguage(language.value));
  exit.addEventListener('click', close);
  play.addEventListener('click', () => {
    if (!paused) return pause();
    paused = false;
    display(index);
  });
  voice.addEventListener('click', () => {
    sound = textOnly || !sound;
    textOnly = false;
    display(index,false);
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !panel.hidden) close();
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && !panel.hidden && !translating) pause();
  });
  document.addEventListener('focusin', event => {
    if (!panel.hidden && !panel.contains(event.target) && !translating) pause();
  });
  window.addEventListener('pagehide', close);
  return {start,close,get active() { return !panel.hidden; }};
}
