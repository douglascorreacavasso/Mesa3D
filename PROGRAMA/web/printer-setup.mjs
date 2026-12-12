// Read-only visual alignment plan. Landmarks are actual outer-perimeter endpoints, not fabricated box corners.
export function recoveryLandmarks(data,layer=0){
 const e=data?.ext;
 if(!e||!Number.isInteger(layer)||layer<0||!data.zs?.length||layer>=data.zs.length)throw Error('Camada inválida.');
 const p=[];
 for(let i=0;i<e.cam.length;i++)if(e.cam[i]===layer&&e.tipo[i]===1){
  for(const v of [[e.x0[i],e.y0[i]],[e.x1[i],e.y1[i]]]){if(!v.every(Number.isFinite))throw Error('Contorno inválido.');p.push(v);}
 }
 if(p.length<4)throw Error('Perímetro externo identificado insuficiente. Selecione referências manualmente no modelo; não use a caixa de purga.');
 const points=[],dirs=[[1,1],[-1,1],[-1,-1],[1,-1]];
 for(const d of dirs){let best=p[0];for(const v of p)if(v[0]*d[0]+v[1]*d[1]>best[0]*d[0]+best[1]*d[1])best=v;if(!points.some(q=>q[0]===best[0]&&q[1]===best[1]))points.push(best.slice());}
 if(points.length<3||!points.slice(2).some(v=>Math.abs((points[1][0]-points[0][0])*(v[1]-points[0][1])-(points[1][1]-points[0][1])*(v[0]-points[0][0]))>1e-8))throw Error('Referências não suficientes para orientar a peça.');
 return {camada:layer+1,z:data.zs[layer],pontos:points.map((xy,i)=>({id:String.fromCharCode(65+i),xy})),aviso:'Referências de perímetro nominal; podem pertencer a múltiplas peças. Confirme orientação, base e altura fisicamente. Não são comandos de movimento.'};
}
