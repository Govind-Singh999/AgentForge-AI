// Original parametric portrait. All parts share one mesh and one draw call.
const vertexSource = `
attribute vec3 point, normal, pigment;
attribute float part;
uniform float yaw, tilt, blink, talk;
varying vec3 colour, surface;
void main() {
  vec3 p = point, n = normal;
  if (part == 2.0) {
    p.y = .045 + (p.y - .045) * blink;
  }
  if (part == 3.0) {
    p.y -= talk * .057;
  }
  if (part == 4.0) {
    p.y = -.344 + (p.y + .344) * (1.0 + 1.05 * talk);
  }
  if (part > 0.0) {
    mat2 turn = mat2(cos(yaw),-sin(yaw),sin(yaw),cos(yaw));
    mat2 nod = mat2(cos(tilt),sin(tilt),-sin(tilt),cos(tilt));
    p.xz = turn * p.xz;
    n.xz = turn * n.xz;
    p.xy = nod * p.xy;
    n.xy = nod * n.xy;
  }
  surface = n;
  colour = pigment;
  gl_Position = vec4(p.x / 1.52, (p.y + .125) / 1.52, -p.z * .5, 1.0);
}`;
const fragmentSource = `
precision mediump float;
varying vec3 colour, surface;
void main(){
  vec3 n = normalize(surface);
  vec3 light = normalize(vec3(-.55,.84,.84));
  float diffuse = max(dot(n, light), 0.0);
  float sheen = pow(max(0.0,dot(n,normalize(light+vec3(0,0,1)))),36.0);
  float rim = pow(1.0 - abs(n.z), 2.0);
  vec3 rgb = colour * (.71 + .34 * diffuse + .07 * n.y);
  rgb += vec3(.085,.07,.052) * sheen + vec3(.09,.175,.2) * rim * max(0.0,n.x+.3);
  gl_FragColor = vec4(rgb,1.0);
}`;

function portrait() {
  const vertices = [], indices = [];
  const tau = Math.PI * 2;
  const skin = 0xe49b70, lip = 0xa33940, hair = 0x2d1d2c, frame = 0x352338;
  const gold = 0xffc96e, pearl = 0xfff5de, jacket = 0x176777;
  let part = 0;

  // Sample a smooth surface, using adjacent points to calculate the lighting normals.
  function surface(colour, columns, rows, at) {
    const rgb = [colour >> 16, (colour >> 8) & 255, colour & 255].map(x => x / 255);
    const points = [];
    for (let j = 0; j <= rows; j++) {
      const row = [];
      for (let i = 0; i < columns; i++) row.push(at(i * tau / columns, j / rows));
      points.push(row);
    }
    for (let j = 0; j <= rows; j++) {
      const base = vertices.length / 10;
      for (let i = 0; i < columns; i++) {
        const next = (i + 1) % columns;
        const left = points[j][(i + columns - 1) % columns], right = points[j][next];
        const below = points[Math.max(0,j-1)][i], above = points[Math.min(rows,j+1)][i];
        const [x,y,z] = right.map((a,k) => a - left[k]);
        const [a,b,c] = above.map((v,k) => v - below[k]);
        const nx = y*c-z*b, ny = z*a-x*c, nz = x*b-y*a;
        const length = Math.hypot(nx,ny,nz) || 1;
        vertices.push(...points[j][i], nx/length, ny/length, nz/length, ...rgb, part);
        if (j < rows) {
          const l = base+i, r = base+next;
          indices.push(l,r,l+columns, r,r+columns,l+columns);
        }
      }
    }
  }

  function oval(colour, x,y,z, w,h,d, angle=0, segments=24) {
    const cos = Math.cos(angle), sin = Math.sin(angle);
    surface(colour, segments, segments / 2, (u,t) => {
      const v = (t-.5) * (Math.PI-.001);
      const dx = w * Math.cos(v) * Math.sin(u), dy = h * Math.sin(v);
      return [x + dx*cos - dy*sin, y + dy*cos + dx*sin, z + d*Math.cos(v)*Math.cos(u)];
    });
  }

  function spline(path,t) {
    const pos = Math.max(0,Math.min(1,t)) * (path.length - 1);
    const i = Math.min(path.length-2,Math.floor(pos)), f = pos-i;
    const before = path[Math.max(0,i-1)], start = path[i];
    const end = path[i+1], after = path[Math.min(i+2,path.length-1)];
    return start.map((b,j) => {
      const a=before[j], c=end[j], d=after[j];
      return b + .5*f*((c-a)+f*((2*a-5*b+4*c-d)+f*(3*(b-c)+d-a)));
    });
  }

  function strand(colour,path,depth=1) {
    surface(colour,10,(path.length-1)*5,(u,t) => {
      const [x,y,z,r] = spline(path,t), p=spline(path,t-.001), q=spline(path,t+.001);
      const angle = Math.atan2(q[1]-p[1],q[0]-p[0]);
      const offset = r*Math.sin(u);
      return [x+offset*Math.sin(angle), y-offset*Math.cos(angle), z+depth*r*Math.cos(u)];
    });
  }

  // Blazer, folded lapels and a light high collar.
  oval(jacket,0,-1.75,-.18,1.04,.67,.56,0,48);
  oval(pearl,0,-1.55,.32,.39,.49,.15);
  oval(skin,0,-.91,.015,.285,.49,.32);
  oval(0xf0e9dc,0,-1.14,.14,.335,.115,.24);
  for (const side of [-1,1]) {
    strand(0x208290,[[side*.32,-1.035,.21,.01],[side*.48,-1.21,.31,.128],
      [side*.37,-1.4,.39,.105],[side*.17,-1.72,.45,.04]],.44);
    strand(0x15536b,[[side*.64,-1.31,.29,.015],[side*.5,-1.46,.35,.1],
      [side*.28,-1.74,.42,.04]],.48);
  }
  oval(gold,.54,-1.445,.414,.049,.049,.015);
  oval(0x62f3db,.54,-1.445,.43,.025,.025,.014);

  // Head profile, hair bun and earrings.
  part = 1;
  oval(hair,.27,1.04,-.38,.43,.305,.355,-.25,36);
  oval(0x198879,.25,.925,-.24,.38,.09,.31,-.23);
  oval(hair,0,.24,-.185,.814,.875,.759,0,48);
  const profile = [[-.80,.005,.005,.19],[-.756,.21,.25,.19],[-.60,.44,.421,.115],
    [-.36,.61,.571,.044],[-.095,.693,.647,0],[.20,.716,.67,0],
    [.53,.66,.614,0],[.78,.49,.44,0],[.92,.005,.005,0]];
  surface(skin,56,40,(u,t) => {
    const [y,w,d,z] = spline(profile,t);
    return [w*Math.sin(u),y,z+d*Math.cos(u)];
  });
  for (const side of [-1,1]) {
    oval(skin,side*.69,-.13,0,.127,.178,.095);
    oval(0xbc6e55,side*.713,-.133,.085,.052,.088,.014);
    oval(gold,side*.727,-.25,.105,.051,.055,.043);
    oval(pearl,side*.723,-.363,.113,.057,.078,.05);
  }
  strand(hair,[[-.69,-.23,.138,.018],[-.702,.21,.27,.095],[-.59,.541,.408,.177],
    [-.265,.699,.527,.184],[.045,.813,.427,.13],[.267,.90,.235,.012]],.82);
  strand(hair,[[.075,.833,.351,.025],[.341,.785,.38,.171],[.575,.537,.344,.171],
    [.693,.208,.253,.108],[.68,-.173,.14,.012]],.86);
  strand(0x543140,[[-.716,.194,.37,.004],[-.55,.558,.57,.026],[-.271,.66,.695,.031],
    [.023,.776,.535,.003]],.4);
  strand(0x482838,[[.22,.854,.508,.006],[.48,.669,.529,.033],[.657,.33,.409,.004]],.28);
  strand(0x39202d,[[-.67,.423,.452,.014],[-.72,.176,.325,.036],[-.659,-.085,.31,.026],
    [-.705,-.268,.232,.003]]);
  // Eyes, brows and rounded dark frames.
  for (const side of [-1,1]) {
    const cx=.301*side;
    strand(hair,[[side*.114,.302,.614,.009],[side*.254,.362,.607,.033],
      [side*.411,.359,.521,.026],[side*.535,.29,.427,.003]]);
    part=2;
    oval(0x47232a,cx,.061,.594,.183,.138,.054,.06*side);
    oval(0xfff4e9,cx,.043,.604,.17,.127,.065,.06*side);
    oval(0x4a2723,cx-.008*side,.047,.666,.095,.108,.026);
    oval(0x1d1721,cx-.008*side,.056,.686,.067,.081,.015);
    oval(0xffffff,cx-.043,.102,.705,.026,.026,.009,0,12);
    oval(0xfde0a1,cx+.031,.008,.701,.012,.012,.007,0,12);
    part=1;
    surface(frame,48,10,(t,v) => {
      const radius=.019+.008*Math.cos(t);
      const x=cx+(.26+radius*Math.cos(v*tau))*Math.sin(t);
      return [x,.043+(.21+radius*Math.cos(v*tau))*Math.cos(t),
        .756-.138*x*x+radius*Math.sin(v*tau)];
    });
    strand(frame,[[side*.552,.107,.713,.026],[side*.68,.105,.473,.022],[side*.718,.045,.065,.014]]);
    oval(gold,side*.562,.11,.728,.018,.015,.015,0,12);
  }
  strand(gold,[[-.06,.079,.761,.015],[0,.099,.774,.016],[.06,.079,.761,.015]]);
  oval(skin,0,-.132,.644,.089,.09,.078);
  oval(0xc97a57,0,-.182,.669,.068,.03,.04);
  part=4;
  oval(0x642739,0,-.374,.619,.158,.045,.034);
  part=1;
  strand(lip,[[-.195,-.31,.584,.008],[-.108,-.337,.64,.02],[0,-.343,.656,.021],
    [.108,-.337,.64,.02],[.195,-.31,.584,.008]]);
  strand(pearl,[[-.14,-.345,.633,.004],[0,-.367,.661,.016],[.14,-.345,.633,.004]],.6);
  part=3;
  strand(0xd75860,[[-.168,-.344,.617,.003],[-.095,-.403,.635,.023],[0,-.426,.639,.035],
    [.095,-.403,.635,.023],[.168,-.344,.617,.003]]);
  return { vertices: new Float32Array(vertices), indices: new Uint16Array(indices) };
}

function compile(gl,type,source) {
  const shader = gl.createShader(type);
  gl.shaderSource(shader,source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader,gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
  return shader;
}

export function mountGuide(canvas) {
  const gl=canvas.getContext('webgl',{alpha:true,antialias:true,powerPreference:'low-power'});
  if (!gl) return null;
  const program=gl.createProgram();
  gl.attachShader(program,compile(gl,gl.VERTEX_SHADER,vertexSource));
  gl.attachShader(program,compile(gl,gl.FRAGMENT_SHADER,fragmentSource));
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program,gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  gl.enable(gl.DEPTH_TEST);
  const {vertices,indices}=portrait();
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER,vertices,gl.STATIC_DRAW);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,indices,gl.STATIC_DRAW);
  for(const [name,offset] of [['point',0],['normal',3],['pigment',6],['part',9]]) {
    const location=gl.getAttribLocation(program,name);
    gl.vertexAttribPointer(location,name==='part'?1:3,gl.FLOAT,false,40,offset*4);
    gl.enableVertexAttribArray(location);
  }
  const uniforms=['yaw','tilt','blink','talk'].map(name=>gl.getUniformLocation(program,name));
  function draw(time,speaking) {
    const yaw=.14+.13*Math.sin(time*1.45);
    const tilt=.042*Math.cos(time*1.8);
    const blink=Math.min(1,.06+Math.abs(time%3.7-3.5)*10);
    const talk=speaking ? .47+.32*Math.sin(time*27)+.19*Math.sin(time*16) : 0;
    [yaw,tilt,blink,talk].forEach((x,i)=>gl.uniform1f(uniforms[i],x));
    gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    gl.drawElements(gl.TRIANGLES,indices.length,gl.UNSIGNED_SHORT,0);
  }
  draw(0,false);
  return draw;
}
