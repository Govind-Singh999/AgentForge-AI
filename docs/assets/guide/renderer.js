import {makeFace} from './face.js';

const vertex = `
attribute vec3 position;
attribute vec2 uv;
attribute vec2 material;
varying vec2 tex, surface;
void main(){
  float w=1.0-position.z/1550.0;
  gl_Position=vec4(position.x/290.0,1.0*w-(position.y+300.0*w)*2.0/676.667,-position.z/320.0,w);
  tex=uv;
  surface=material;
}`;
const fragment = `
precision mediump float;
uniform sampler2D portrait;
varying vec2 tex, surface;
void main(){
  vec3 color=texture2D(portrait,tex).rgb;
  if(surface.x>.5&&surface.x<1.5) color=vec3(.149,.042,.055);
  if(surface.x>1.5&&surface.x<2.5) color=vec3(.56,.20,.21);
  gl_FragColor=vec4(color*surface.y,1.0);
}`;

function webgl(canvas,mesh,image){
  const gl=canvas.getContext('webgl',{alpha:false,antialias:true,powerPreference:'low-power'});
  if(!gl) return null;
  const program=gl.createProgram();
  for(const [type,source] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]]){
    const shader=gl.createShader(type);
    gl.shaderSource(shader,source);
    gl.compileShader(shader);
    gl.attachShader(program,shader);
    gl.deleteShader(shader);
  }
  gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS)) throw Error('Guide shader unavailable');
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER,mesh.buffer.byteLength,gl.DYNAMIC_DRAW);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,mesh.indices,gl.STATIC_DRAW);
  for(const [name,size,offset] of [['position',3,0],['uv',2,12],['material',2,20]]){
    const loc=gl.getAttribLocation(program,name);
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc,size,gl.FLOAT,false,28,offset);
  }
  gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
  for(const p of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D,p,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,image);
  gl.enable(gl.DEPTH_TEST);
  gl.clearColor(.08,.18,.25,1);
  return state=>{
    gl.bufferSubData(gl.ARRAY_BUFFER,0,mesh.pose(state));
    gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    gl.drawElements(gl.TRIANGLES,mesh.innerCount,gl.UNSIGNED_SHORT,0);
    // Eyelids and lips occlude their sockets even at full closure.
    gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.drawElements(gl.TRIANGLES,mesh.indices.length-mesh.innerCount,gl.UNSIGNED_SHORT,mesh.innerCount*2);
  };
}

// Same 3D rig on devices with WebGL disabled. Project and rasterize triangles
// into a smaller depth buffer, with bilinear filtering for the portrait.
function software(canvas,mesh,image){
  const w=canvas.width=264,h=canvas.height=308;
  const ctx=canvas.getContext('2d',{alpha:false});
  const source=document.createElement('canvas');
  const tw=source.width=image.naturalWidth, th=source.height=image.naturalHeight;
  const src=source.getContext('2d',{willReadFrequently:true});
  src.drawImage(image,0,0);
  const pixels=src.getImageData(0,0,tw,th).data;
  const frame=ctx.createImageData(w,h), out=frame.data, depth=new Float32Array(w*h);
  const {indices,innerCount}=mesh;
  return state=>{
    const data=mesh.pose(state);
    for(let i=0;i<data.length;i+=7){
      const scale=w/(580*(1-data[i+2]/1550));
      data[i]=data[i]*scale+w*.5-.5;
      data[i+1]=data[i+1]*scale+w*300/580-.5;
      data[i+3]=Math.max(0,Math.min(tw-1.01,data[i+3]*tw-.5));
      data[i+4]=Math.max(0,Math.min(th-1.01,data[i+4]*th-.5));
    }
    depth.fill(-500);
    for(let i=0;i<indices.length;i+=3){
      if(i===innerCount) depth.fill(-500);
      const a=indices[i]*7,b=indices[i+1]*7,c=indices[i+2]*7;
      const ax=data[a],ay=data[a+1],bx=data[b],by=data[b+1],cx=data[c],cy=data[c+1];
      const x0=Math.max(0,Math.ceil(Math.min(ax,bx,cx))),x1=Math.min(w-1,Math.max(ax,bx,cx));
      const y0=Math.max(0,Math.ceil(Math.min(ay,by,cy))),y1=Math.min(h-1,Math.max(ay,by,cy));
      const det=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy);
      if(Math.abs(det)<1e-6 || x1<x0 || y1<y0) continue;
      for(let y=y0;y<=y1;y++) for(let x=x0;x<=x1;x++){
        const l=((by-cy)*(x-cx)+(cx-bx)*(y-cy))/det;
        const m=((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/det;
        const n=1-l-m;
        if(l<-.00001||m<-.00001||n<-.00001) continue;
        const z=l*data[a+2]+m*data[b+2]+n*data[c+2], idx=y*w+x;
        if(depth[idx]>z) continue;
        depth[idx]=z;
        const shade=l*data[a+6]+m*data[b+6]+n*data[c+6],kind=data[a+5],o=idx*4;
        if(kind===1||kind===2){
          out[o]=(kind===1?38:143)*shade;
          out[o+1]=(kind===1?11:51)*shade;
          out[o+2]=(kind===1?14:54)*shade;
        } else {
          const u=l*data[a+3]+m*data[b+3]+n*data[c+3], v=l*data[a+4]+m*data[b+4]+n*data[c+4];
          const s=(Math.floor(v)*tw+Math.floor(u))*4, fu=u%1, fv=v%1;
          for(let channel=0;channel<3;channel++){
            const p=s+channel,q=p+tw*4;
            out[o+channel]=shade*((1-fv)*((1-fu)*pixels[p]+fu*pixels[p+4])+fv*((1-fu)*pixels[q]+fu*pixels[q+4]));
          }
        }
        out[o+3]=255;
      }
    }
    ctx.putImageData(frame,0,0);
  };
}

export function makeRenderer(host) {
  const mesh=makeFace(),image=host.querySelector('img');
  let canvas,draw;
  function setup(cpu=false){
    canvas?.remove();
    canvas=document.createElement('canvas');
    canvas.width=432;
    canvas.height=504;
    draw=null;
    if(!cpu) {
      try { draw=webgl(canvas,mesh,image); }
      catch { return setup(true); }
    }
    if(!draw) draw=software(canvas,mesh,image);
    else canvas.addEventListener('webglcontextlost',()=>setup(true),{once:true});
    host.append(canvas);
  }
  setup();
  return state=>draw(state);
}
