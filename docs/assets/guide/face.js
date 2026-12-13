import {depthAt} from './head-shape.js';

// Bind the approved portrait to a head in camera space. The two lid rims,
// lip rims, eyes, upper dental arch, tongue and jaw are separate surfaces.
// Coordinates follow the 580 by 800 portrait, with positive Z toward us.
const clamp = x => Math.min(1,Math.max(0,x));
function ramp(a,b,x) {
  const u=clamp((x-a)/(b-a));
  return u*u*(3-2*u);
}
function curve(points,x) {
  for (let i=1; i<points.length; i++) {
    const [a,y]=points[i-1], [b,v]=points[i];
    if(x<=b) return y + (v-y)*clamp((x-a)/(b-a));
  }
  return points.at(-1)[1];
}

const eyes = [
  [[238,259],[243,256],[248,252],[254,249],[260,247],[266,247.2],[273,248],[281,250.3],[288,253],[293,255]],
  [[238,259],[247,260],[256,260],[264,259],[272,258],[282,256],[293,255]],
  [[344,249],[349,245],[355,241],[361,237],[370,234],[376,233.5],[383,234.1],[390,236],[395,238],[400,239]],
  [[344,249],[352,247],[358,246],[367,245],[376,244.8],[383,243],[390,241],[400,239]]
];
const lipTop = [[276,350],[282,347.5],[288,346.6],[297,347.4],[304,346.8],[313,347.5],[320,348.6],[329,348],[335,348.5],[343,345.4],[351,343.6],[358,342.3],[366,340.4],[373,338.7],[381,335.8],[387,336]];
const lipBase = [[276,350],[282,354],[289,357],[296,359.6],[308,361],[320,361.7],[332,362.3],[342,360.7],[350,358.2],[360,354.6],[370,350.8],[378,345.6],[383,341],[387,336]];
const incisors = [[286,347],[290,354.8],[294,357],[296,356],[299,358],[302,356.2],[306,359.7],[310,359.6],[312,357],[315,359.6],[320,359.6],[322,358.5],[325,360.8],[334,360.4],[336,359],[339,360],[348,358.6],[350,354.8],[353,355.6],[358,353.5],[359,351.4],[361,353],[365,352],[367,349.5],[369,349.8],[374,346.5],[378,340],[379,338]];
const hairLeft = [[0,240],[23,222],[58,187],[116,148],[200,120],[265,99],[346,69],[439,57],[515,78],[640,98],[800,122]];
const hairRight= [[0,339],[23,349],[53,385],[113,412],[179,443],[260,453],[332,452],[402,465],[492,495],[550,535],[800,535]];

export function makeFace() {
  const vertices=[], triangles=[];
  const cols=[0,48,78,96,120,144,166,184,198,210,222,230,234,236];
  for(let x=238;x<=402;x+=2) cols.push(x);
  cols.push(405,411,420,430,440,452,466,482,502,525,552,580);
  // A pinhole camera with the resting texture projected along camera rays.
  function add(x,y,z=depthAt(x,y),kind=0) {
    const hair=ramp(curve(hairLeft,y)-16,curve(hairLeft,y)+10,x)
      *ramp(curve(hairRight,y)+15,curve(hairRight,y)-10,x);
    const head=hair*ramp(6,50,y)*ramp(630,426,y);
    const neck=ramp(450,620,y)*ramp(800,692,y)*ramp(30,130,x)*ramp(573,467,x);
    // Precompute inverse projection, skin weights and UVs once.
    const v={x:(x-290)*(1-z/1550),y:(y-300)*(1-z/1550),z,
      u:x/580,v:y/800,kind,head,neck,brow:0,lid:0,lidDepth:0,lash:0,look:0,
      jaw:0,cheek:0,round:0,press:0,lip:0,corner:0,shade:1};
    vertices.push(v);
    return v;
  }
  function sheet(xs,rows,vertex) {
    const start=vertices.length, stride=xs.length;
    for(let i=0;i<rows.length;i++) {
      for(let j=0;j<stride;j++) {
        vertex(xs[j],rows[i]);
        if(i && j) {
          const a=start+(i-1)*stride+j-1;
          triangles.push(a,a+stride,a+1,a+1,a+stride,a+stride+1);
        }
      }
    }
  }
  // The corneas stay behind the lids. Shift only the eyeballs on small saccades.
  for(const [cx,cy] of [[263,252],[372,238]]) {
    const xs=cols.filter(x=>Math.abs(x-cx)<35);
    sheet(xs,[-16,-10,-6,-3,0,3,6,10,16],(x,h)=>{
      const y=cy+h-.12*(x-cx);
      const d=Math.hypot(x-cx,h);
      const z=-8 - (32-Math.sqrt(Math.max(0,32*32-d*d)));
      const v=add(x,y,z);
      v.look=ramp(23,10,d);
    });
  }
  // Interior of the mouth and the curved tongue move behind the lip aperture.
  const arch=cols.filter(x=>x>=265 && x<=398);
  sheet(arch,[0,.21,.37,.53,.67,.82,1],(x,t)=>{
    const u=(x-332)/64;
    const v=add(x,326+t*72-7*u,-14-26*u*u,1);
    v.shade=.5+.48*(1-u*u)*Math.sin(t*Math.PI);
  });
  sheet(arch,[0,.08,.24,.4,.6,.88,1],(x,t)=>{
    const u=(x-332)/57;
    const v=add(x,357+u*u*4-7*u+23*t,1-35*u*u-12*(t-.45)**2,2);
    v.jaw=.55;
    v.shade=.26+.64*(1-u*u)*Math.sin(t*Math.PI);
  });
  // The upper teeth are fixed to the skull, never to the moving lower lip.
  sheet(arch.filter(x=>x>=286 && x<=378),[0,.46,.84,1],(x,t)=>{
    const u=(x-332)/54, y=curve(incisors,x);
    const v=add(x,y-(1-t)*17,11-32*u*u-4*(t-.67)**2,3);
    v.v=(curve(lipTop,x)+1.85+(y-curve(lipTop,x)-2.1)*(.38+.62*t))/800;
    v.shade=(.81+.18*Math.sin(t*2.6))*(1-.23*u*u);
  });
  const innerCount=triangles.length;

  // Shared seams bound each region. The upper lid rolls over the eye while
  // the lower lid lifts slightly. The lash line keeps its thickness.
  const eyeLine=x=>286-.127*x;
  const upperSeam=x=>eyeLine(x)-31, lowerSeam=x=>eyeLine(x)+26;
  const forehead=[0,17,34,50,72,96,116,136,154,171,180,189,198,205];
  sheet(cols,forehead,(x,y)=>{
    const v=add(x, y===205?upperSeam(x):Math.min(y,upperSeam(x)-.65*(205-y)));
    v.brow=ramp(171,205,y)*ramp(40,22,Math.min(Math.abs(x-263),Math.abs(x-372)));
  });
  for(const upper of [true,false]) {
    const rows=upper?[1,.8,.6,.45,.34,.23,.15,.09,.05,0]:[0,.1,.22,.4,.65,1];
    sheet(cols,rows,(x,t)=>{
      const e=x<320?0:2;
      const active=x>=eyes[e][0][0] && x<=eyes[e].at(-1)[0];
      const top=active?curve(eyes[e],x):eyeLine(x);
      const low=active?curve(eyes[e+1],x):top;
      const edge=upper?top-Math.min(2,(low-top)*.21):low+Math.min(1,(low-top)*.14);
      const y=edge+((upper?upperSeam(x):lowerSeam(x))-edge)*t;
      const v=add(x,y);
      const gap=low-top+Math.min(2,(low-top)*.21)+Math.min(1,(low-top)*.14);
      const blend=upper?ramp(.72,.095,t):ramp(.63,0,t);
      v.lid=gap*(upper ? .916 : -.12)*blend;
      v.lidDepth=gap*.18*blend;
      v.lash=ramp(1,9,gap)*(upper?ramp(.145,.035,t):.3*ramp(.12,0,t));
      if(upper) v.brow=ramp(.38,1,t)*ramp(40,22,Math.min(Math.abs(x-263),Math.abs(x-372)));
    });
  }
  sheet(cols,[0,.14,.28,.42,.56,.68,.78,.84,.9,.95,1],(x,t)=>{
    const y=lowerSeam(x)*(1-t)+317*t;
    const v=add(x,y);
    v.cheek=Math.sin(t*Math.PI)*Math.exp(-(((Math.abs(x-324)-73)/30)**2+((y-294)/19)**2));
  });
  // A pair of continuous rings from the upper/lower vermilion to the cheek.
  // Mouth width, forward protrusion and bilabial contact are independent.
  const chin=x=>ramp(115,66,Math.abs(x-340));
  for(const upper of [true,false]) {
    const rows=upper?[1,.83,.65,.5,.37,.23,.12,.05,0]:[0,.056,.12,.21,.31,.47,.68,.84,1];
    sheet(cols,rows,(x,t)=>{
      const a=curve(lipTop,x), b=curve(lipBase,x), edge=upper?a:b;
      const y=edge+((upper?317:402)-edge)*t;
      const v=add(x,y);
      const u=(x-331.5)/55.5, d=Math.abs(u);
      const feather=ramp(1.57,1,d);
      const middle=Math.max(0,1-u*u);
      const follow=ramp(1,upper ? .26 : .22,t);
      v.lip=feather*follow;
      v.round=-Math.max(-1,Math.min(1,u))*(1-.25*Math.min(d*d,1))*v.lip;
      v.corner=Math.min(1,d*d)*v.lip;
      v.press=(b-a)*(upper ? .39 : -.63)*follow;
      v.jaw=upper?-.115*middle*follow
        :middle**1.23*(1-t)+chin(x)*.72*t;
    });
  }
  sheet(cols,[402,414,424,432,444,460,484,510,550,590,648,720,800],(x,y)=>{
    const v=add(x,y);
    v.jaw=.72*chin(x)*ramp(499,432,y);
  });

  const buffer=new Float32Array(7*vertices.length);
  function pose({yaw,nod,roll,blink,brow,lookX,lookY,breath,jaw,press,round,active,spread}) {
    const cy=Math.cos(yaw),sy=Math.sin(yaw);
    const cn=Math.cos(nod),sn=Math.sin(nod);
    const cr=Math.cos(roll),sr=Math.sin(roll);
    const cj=Math.cos(jaw/132),sj=Math.sin(jaw/132);
    let offset=0;
    for(let i=0;i<vertices.length;i++){
      const p=vertices[i];
      // Hinge about the temporomandibular joints, then rotate the skull
      // around the neck. Hair tips, shoulders and backdrop have separate weights.
      let x=p.x+p.round*(round*23+5*active-spread*4)-p.cheek*active;
      let y=p.y+p.lid*blink-p.brow*brow+p.press*press+p.corner*(6*active+round*.5)+p.lip*round*7.5+p.cheek*active;
      let z=p.z+p.lip*(round*12+press*2)+p.lidDepth*blink*(1-blink);
      const dy=y+25, dz=z+119;
      y+=p.jaw*((cj-1)*dy+sj*dz);
      z+=p.jaw*((cj-1)*dz-sj*dy);
      const a=x-36,b=y+17,c=z+103;
      const tx=cy*a+sy*c, tz=cy*c-sy*a, ty=cn*b+sn*tz;
      x+=p.head*(cr*tx-sr*ty-a);
      y+=p.head*(sr*tx+cr*ty-b)+p.neck*breath;
      z+=p.head*(cn*tz-sn*b-c);
      buffer[offset++]=x;
      buffer[offset++]=y;
      buffer[offset++]=z;
      buffer[offset++]=p.u-lookX*p.look/580;
      buffer[offset++]=p.v-lookY*p.look/800;
      buffer[offset++]=p.kind;
      buffer[offset++]=p.shade*(1+(.5-p.u)*yaw*1.8-p.lip*round*.049-p.lash*blink*.63-(p.kind===3 ? .44*round : 0));
    }
    return buffer;
  }
  return {pose,indices:new Uint16Array(triangles),innerCount,buffer};
}
