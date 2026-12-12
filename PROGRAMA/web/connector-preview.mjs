// Coordinates in mm, Y up. Pure helpers shared by the SVG editor and its tests.
export function sectionViewport(points,width=480,height=260,pad=24){
 if(!Array.isArray(points)||points.length<3||points.some(p=>!Array.isArray(p)||p.length!==2||!p.every(Number.isFinite))||![width,height,pad].every(Number.isFinite)||pad<0||width<=2*pad||height<=2*pad)throw Error('Contorno ou área visual inválida.');
 const min=[0,1].map(j=>Math.min(...points.map(p=>p[j]))),max=[0,1].map(j=>Math.max(...points.map(p=>p[j]))),w=max[0]-min[0],h=max[1]-min[1];
 if(w<=0||h<=0)throw Error('Seção sem área.');
 const scale=Math.min((width-2*pad)/w,(height-2*pad)/h),cx=(min[0]+max[0])/2,cy=(min[1]+max[1])/2;
 return {width,height,scale,toScreen:([x,y])=>[width/2+(x-cx)*scale,height/2-(y-cy)*scale],toModel:([x,y])=>[cx+(x-width/2)/scale,cy-(y-height/2)/scale]};
}
export function snapPoint(point,step=.1){
 if(!Array.isArray(point)||point.length!==2||!point.every(Number.isFinite)||!Number.isFinite(step)||step<=0)throw Error('Ponto inválido.');
 return point.map(v=>Number((Math.round(v/step)*step).toFixed(8)));
}
export function nearestMarker(point,markers,maxDistance=16){
 if(!Array.isArray(point)||point.length!==2||!point.every(Number.isFinite)||!Number.isFinite(maxDistance)||maxDistance<0)throw Error('Seleção inválida.');
 let best=-1,d=maxDistance;for(let i=0;i<markers.length;i++){const p=markers[i];if(!p||p.length!==2||!p.every(Number.isFinite))continue;const q=Math.hypot(point[0]-p[0],point[1]-p[1]);if(q<d||q===d&&best<0){best=i;d=q;}}return best;
}
export function svgPoint(svg,clientX,clientY){
 const matrix=svg.getScreenCTM();if(!matrix)throw Error('Editor visual indisponível.');
 const p=svg.createSVGPoint();p.x=clientX;p.y=clientY;const q=p.matrixTransform(matrix.inverse());return [q.x,q.y];
}
