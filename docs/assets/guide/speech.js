// Visemes: jaw opening, lip closure, rounding, side stretch, articulation.
// The relaxed pose R is the original small smile.
const shapes = {
  R:[0,0,0,0,0], A:[19,0,.07,.3,1], E:[8,0,.02,.88,1], I:[2,.12,0,1,1],
  O:[13,0,.84,0,1], U:[2,.13,1,0,1], M:[0,1,.04,0,1], F:[0,.72,.08,.1,1],
  S:[0,.39,.17,.3,1], L:[3,.18,.12,.1,1], H:[9,0,.17,.1,1]
};
const clamp=x=>Math.max(0,Math.min(1,x));
const curve=x=>x*x*(3-2*x);

function timeline() {
  const cues=[];
  let duration=0;
  function add(key,ms,index) {
    const last=cues.at(-1);
    if(last && last.key===key && last.index===index) last.end+=ms;
    else cues.push({key,start:duration,end:duration+ms,index});
    duration+=ms;
  }
  function sample(ms) {
    if(ms<0 || ms>=duration) return shapes.R;
    let low=0,high=cues.length-1;
    while(low<high) {
      const i=(high+low)>>1;
      if(cues[i].end<=ms) low=i+1;
      else high=i;
    }
    const cue=cues[low],center=(cue.start+cue.end)/2;
    const other=ms<center?cues[low-1]:cues[low+1];
    if(!other) return shapes[cue.key];
    // Coarticulate across phonemes, holding vowels and real pauses.
    const advance=ms<center?cue.start-ms:ms-cue.end;
    const here=Math.min(64,(cue.end-cue.start)*.49);
    const there=Math.min(64,(other.end-other.start)*.49);
    const mix=curve(clamp((advance+here)/(here+there)));
    return shapes[cue.key].map((v,i)=>v+(shapes[other.key][i]-v)*mix);
  }
  return {add,sample,cues};
}

// Each audio frame is sampled from the media clock, never a repeating timer.
export function recordedMotion(encoded,player) {
  const track=timeline();
  for(const [,key,count] of encoded.matchAll(/([A-Z])(\d+)/g)) track.add(key,Number(count)*25);
  return {read:()=>player.paused || player.ended || player.readyState<2
    ? shapes.R : track.sample(player.currentTime*1000+42)};
}

const spelling=[
  ['M',/[bmpбмпبمپمबभपफमবভপফমபமబభపఫమಪಬಮപബമપબમਪਬਮ]/u],
  ['F',/[fvфвफवভவవವവવਵ]/u],
  ['U',/[uwúüùûуўوउऊुूউঊুূஉஊுூఉఊుూಉಊುೂഉഊുൂઉઊુૂਉਊੁੂうぅウ]/u],
  ['O',/[oóòôöоओऔोौওঔোৌஒஓொோఒఓొోಒಓೊೋഒഓൊോઓઔોૌਓਔੋੌおオ]/u],
  ['A',/[aáàäâãåæаاآअआाঅআাঅઆાਅਆਾਅஅஆாఅఆాಅಆಾഅആാあア]/u],
  ['E',/[eéèêëеэएऐेैএঐেৈએઐેૈਏਐੇੈஎஏெேఎఏెేಎಏೆೇഎഏെേえエ]/u],
  ['I',/[iyíìîïиыیيइईिीইঈিীઇઈિીਇਈਿੀஇஈிீఇఈిీಇಈಿೀഇഈിീいイ]/u],
  ['S',/[csztjxсзтшчжسشتزतटदडसशषचতটদসশষசதடతటదసತಟದಸതടദസ]/u],
  ['L',/[lnrлнрلنرलनरळলনরலனநரలనరಲನರലനര]/u]
];
function classify(c){
  return spelling.find(([,re])=>re.test(c))?.[0] || 'H';
}

// SpeechSynthesis provides timing callbacks on some devices and only
// start/end on others. Keep character offsets in UTF-16 for both.
export function nativeMotion(utterance,start) {
  const track=timeline(), speed=utterance.rate||1, line=utterance.text;
  let i=0,rate=1,anchor=start,position=0,last=-1;
  while(i<line.length) {
    const letter=String.fromCodePoint(line.codePointAt(i));
    const c=letter.toLowerCase();
    const pair=line.slice(i,i+2).toLowerCase();
    if(/\s/u.test(c)) track.add('R',28/speed,i);
    else if(/[.?!।。？！]/u.test(c)) track.add('R',290/speed,i);
    else if(/[,;:،、，]/u.test(c)) track.add('R',155/speed,i);
    else if(/\p{N}/u.test(c)){
      track.add('S',72/speed,i); track.add('A',100/speed,i); track.add('I',85/speed,i);
    } else if(/[\p{Script=Han}\p{Script=Hangul}\p{Script=Hiragana}\p{Script=Katakana}]/u.test(c)){
      track.add('L',74/speed,i);
      const vowel=classify(c);
      track.add(vowel==='H'?['A','E','O','I','H'][i%5]:vowel,122/speed,i);
    } else if(/^(oo|ee|ph|sh|ch|th)$/.test(pair)){
      track.add(({oo:'U',ee:'I',ph:'F',sh:'S',ch:'S',th:'S'})[pair],105/speed,i++);
    } else if(/[\p{L}\p{M}]/u.test(c)&&!/[्্்్್്્੍]/u.test(c)){
      const key=classify(c);
      const base='AEIOU'.includes(key)?92:key==='M'?76:63;
      track.add(key,base/speed,i);
      if(/[क-हক-হக-ஹక-హಕ-ಹക-ഹક-હਕ-ਹ]/u.test(c)&&/\p{L}/u.test(line[i+1]||'')) track.add('H',55/speed,i);
    }
    i+=letter.length;
  }
  return {
    boundary(index,now) {
      if(!Number.isFinite(index)||index<=last) return;
      const cue=track.cues.find(v=>v.index>=index);
      if(!cue) return;
      if(last>=0 && now-anchor>100) {
        const speedHint=(cue.start-position)/(now-anchor);
        rate=.65*rate+.35*Math.min(1.65,Math.max(.6,speedHint));
      }
      last=index;position=cue.start;anchor=now;
    },
    read:now=>track.sample(position+(now-anchor)*rate+28)
  };
}
