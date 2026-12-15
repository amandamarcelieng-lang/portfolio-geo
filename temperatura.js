(function(){
  if(!window.L)return;
  var $=function(id){return document.getElementById(id)};
  var NOMES={verao:'Verão',inverno:'Inverno'};
  var R=null,season='verao',grades={},overlays={},mapa;
  var fmt=function(x,d){if(Math.abs(x)<.05)x=0;return x.toLocaleString('pt-BR',{minimumFractionDigits:d==null?1:d,maximumFractionDigits:d==null?1:d})};

  /* ---------- Web Mercator (mesma projeção da imagem) ---------- */
  var RE=6378137;
  function mx(lon){return RE*lon*Math.PI/180}
  function my(lat){return RE*Math.log(Math.tan(Math.PI/4+lat*Math.PI/360))}

  /* ---------- UTM 23S -> lat/lon (para desenhar os rios) ---------- */
  var A_=6378137,F_=1/298.257223563,N_=F_/(2-F_),K0=.9996,E0=500000,N0=1e7,L0=-45*Math.PI/180;
  var AA=A_/(1+N_)*(1+N_*N_/4+N_*N_*N_*N_/64);
  var be=[N_/2-2*N_*N_/3+37*N_*N_*N_/96,N_*N_/48+N_*N_*N_/15,17*N_*N_*N_/480];
  var de=[2*N_-2*N_*N_/3-2*N_*N_*N_,7*N_*N_/3-8*N_*N_*N_/5,56*N_*N_*N_/15];
  function toLL(e,n){
    var xi=(n-N0)/(K0*AA),eta=(e-E0)/(K0*AA),X=xi,Y=eta,j;
    for(j=1;j<=3;j++){X-=be[j-1]*Math.sin(2*j*xi)*Math.cosh(2*j*eta);Y-=be[j-1]*Math.cos(2*j*xi)*Math.sinh(2*j*eta)}
    var chi=Math.asin(Math.sin(X)/Math.cosh(Y)),p=chi;
    for(j=1;j<=3;j++)p+=de[j-1]*Math.sin(2*j*chi);
    return [p*180/Math.PI,(L0+Math.atan2(Math.sinh(Y),Math.cos(X)))*180/Math.PI];
  }

  fetch('temperatura/resultados.json').then(function(r){return r.json()}).then(function(j){R=j;iniciar()}).catch(function(){
    $('tp-read').innerHTML='<b>Não consegui carregar os dados</b><p>Atualize a página. Se continuar, os arquivos estão na pasta temperatura/.</p>';
  });

  function carregarGrade(chave){
    return new Promise(function(ok){
      var im=new Image();
      im.onload=function(){
        var c=document.createElement('canvas');c.width=im.width;c.height=im.height;
        var x=c.getContext('2d',{willReadFrequently:true});x.drawImage(im,0,0);
        grades[chave]={w:im.width,h:im.height,d:x.getImageData(0,0,im.width,im.height).data};ok()
      };
      im.onerror=ok;im.src='temperatura/grade_'+chave+'.png?v=1';
    });
  }
  function valor(chave,lat,lon){
    var g=grades[chave];if(!g)return null;
    var b=R.bounds,x0=mx(b[0][1]),x1=mx(b[1][1]),y0=my(b[0][0]),y1=my(b[1][0]);
    var fx=(mx(lon)-x0)/(x1-x0),fy=(y1-my(lat))/(y1-y0);
    if(fx<0||fx>=1||fy<0||fy>=1)return null;
    var i=(Math.floor(fy*g.h)*g.w+Math.floor(fx*g.w))*4,v=g.d[i];
    return v?10+(v-1)/5:null;
  }

  function iniciar(){
    mapa=L.map('tp-map',{zoomControl:false,minZoom:10,maxZoom:17,tap:true}).setView([-22.9,-43.03],11);
    L.control.zoom({position:'topright'}).addTo(mapa);
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> · Landsat 8 (USGS)'}).addTo(mapa);
    ['verao','inverno'].forEach(function(k){
      overlays[k]=L.imageOverlay('temperatura/lst_'+k+'.png?v=1',R.bounds,{opacity:.8,interactive:false});
    });
    overlays[season].addTo(mapa);
    mapa.fitBounds(R.bounds,{padding:[8,8]});setTimeout(function(){mapa.invalidateSize();mapa.fitBounds(R.bounds,{padding:[8,8]})},300);

    var rios=L.layerGroup();
    if(window.HID){window.HID.lines.forEach(function(l){var p=[];for(var i=0;i<l.length;i+=2)p.push(toLL(l[i],l[i+1]));L.polyline(p,{color:'#0a60c7',weight:1.6,opacity:.9,interactive:false}).addTo(rios)})}
    $('tp-riv').onchange=function(){this.checked?rios.addTo(mapa):mapa.removeLayer(rios)};
    $('tp-op').oninput=function(){var o=this.value/100;for(var k in overlays)overlays[k].setOpacity(o)};

    document.querySelectorAll('.tp-seg button').forEach(function(b){
      b.onclick=function(){trocar(b.getAttribute('data-s'))};
    });
    Promise.all([carregarGrade('verao'),carregarGrade('inverno')]);
    mapa.on('click',function(e){ler(e.latlng.lat,e.latlng.lng)});
    trocar('verao',true);
    textos();graficos();
  }

  var pin=null;
  function trocar(k,first){
    if(!first){mapa.removeLayer(overlays[season]);overlays[k].addTo(mapa)}
    season=k;
    document.querySelectorAll('.tp-seg button').forEach(function(b){var on=b.getAttribute('data-s')===k;b.classList.toggle('on',on);b.setAttribute('aria-selected',on)});
    var e=R.escala[k];$('tp-lo').textContent=fmt(e[0])+' °C';$('tp-hi').textContent=fmt(e[1])+' °C';
    var c=R.cenas[k];
    $('tp-stats').innerHTML=[['Média',c.media],['Mediana',c.mediana],['Mais frio (5%)',c.p5],['Mais quente (5%)',c.p95]].map(function(a){return '<div><small>'+a[0]+' · '+NOMES[k]+'</small><b>'+fmt(a[1])+' °C</b></div>'}).join('');
  }

  function ler(lat,lon){
    if(pin)mapa.removeLayer(pin);
    pin=L.circleMarker([lat,lon],{radius:8,color:'#fff',weight:3,fillColor:'#0a84ff',fillOpacity:1,interactive:false}).addTo(mapa);
    var v=valor('verao',lat,lon),w=valor('inverno',lat,lon),el=$('tp-read');
    if(v==null&&w==null){el.innerHTML='<b>Sem dado neste ponto</b><p>Água, nuvem ou fora da área estudada (Niterói e entorno). Toque em um ponto de terra.</p>';return}
    var h='<b>Temperatura da superfície neste ponto</b><div class="tp-two"><div><small>Verão</small><strong>'+(v==null?'—':fmt(v)+'°')+'</strong></div><div><small>Inverno</small><strong>'+(w==null?'—':fmt(w)+'°')+'</strong></div></div>';
    if(v!=null){var m=R.cenas.verao.media;var d=v-m;h+='<p class="tp-diff">No verão, este ponto está <b>'+fmt(Math.abs(d))+' °C '+(d>=0?'acima':'abaixo')+'</b> da média da área ('+fmt(m)+' °C).</p>'}
    el.innerHTML=h;
  }

  /* ---------- textos e achados, sempre a partir dos números ---------- */
  function textos(){
    var fv=R.faixas_ndvi.verao,fi=R.faixas_ndvi.inverno,dv=fv[0].lst_media-fv[3].lst_media,di=fi[0].lst_media-fi[3].lst_media;
    $('tp-f1-t').textContent='Até '+fmt(dv)+' °C de diferença entre o concreto e a mata';
    $('tp-f1').textContent='No verão, áreas construídas ou de solo exposto ficam em média a '+fmt(fv[0].lst_media)+' °C; a vegetação densa, a '+fmt(fv[3].lst_media)+' °C. No inverno a diferença cai para '+fmt(di)+' °C.';
    var dif=R.diferenca.media;
    $('tp-f2-t').textContent='O verão é '+fmt(dif)+' °C mais quente que o inverno na superfície';
    $('tp-f2').textContent='A média da superfície foi de '+fmt(R.cenas.verao.media)+' °C em fevereiro de 2019 e de '+fmt(R.cenas.inverno.media)+' °C em junho de 2020, no mesmo horário (cerca de 9h50). No verão, o pico chegou a '+fmt(R.cenas.verao.maximo)+' °C.';
    var e=R.estratificado.verao[3],ei=R.estratificado.inverno[3];
    var kp=Object.keys(e).filter(function(k){return /^perto/.test(k)})[0],kl=Object.keys(e).filter(function(k){return /^longe/.test(k)})[0];
    var dpv=e[kp].lst-e[kl].lst,dpi=ei[kp].lst-ei[kl].lst;
    $('tp-f3-t').textContent='Perto dos rios, quase nenhuma diferença';
    $('tp-f3').textContent='Na mata densa, a diferença entre pontos a até 150 m de um rio e pontos a mais de 600 m foi de '+fmt(dpv,1)+' °C no verão e de '+fmt(dpi,1)+' °C no inverno, dentro da incerteza do método.';
    $('tp-honest').innerHTML='<b>Leitura honesta:</b> esperava ver um efeito de resfriamento perto dos rios e os dados de 30 m não mostram um efeito claro. Isso não prova que não existe. Muitos rios de Niterói são canalizados ou estreitos demais para um pixel de 30 m, e a hidrografia vem de um mapa de planejamento. O que aparece com força é o papel da vegetação.';
  }

  /* ---------- gráficos em SVG ---------- */
  var COR={verao:'#ff9f0a',inverno:'#0a84ff'};
  function barras(el,rotulos,series,unid){
    var W=760,pad=44,H=300,all=[];series.forEach(function(s){all=all.concat(s.v)});
    var lo=Math.floor(Math.min.apply(null,all)-2),hi=Math.ceil(Math.max.apply(null,all)+1),n=rotulos.length,gw=(W-pad-10)/n,bw=Math.min(54,gw/(series.length+1));
    var s='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Gráfico de barras">';
    for(var t=lo;t<=hi;t+=2){var y=H-34-(t-lo)/(hi-lo)*(H-60);s+='<line x1="'+pad+'" x2="'+(W-6)+'" y1="'+y+'" y2="'+y+'" stroke="#e3e9f0"/><text x="'+(pad-8)+'" y="'+(y+4)+'" font-size="12" fill="#6b7a88" text-anchor="end">'+t+'</text>'}
    rotulos.forEach(function(r,i){
      var cx=pad+gw*i+gw/2;
      series.forEach(function(se,j){
        var v=se.v[i],h=(v-lo)/(hi-lo)*(H-60),x=cx-bw*series.length/2+j*bw+2,y=H-34-h;
        s+='<rect x="'+x+'" y="'+y+'" width="'+(bw-4)+'" height="'+h+'" rx="8" fill="'+se.c+'"/><text x="'+(x+(bw-4)/2)+'" y="'+(y-6)+'" font-size="12.5" font-weight="700" fill="#14202b" text-anchor="middle">'+fmt(v)+'</text>';
      });
      var ls=r.split('|');ls.forEach(function(l,k){s+='<text x="'+cx+'" y="'+(H-14+k*14-(ls.length-1)*7)+'" font-size="12" fill="#33424f" text-anchor="middle">'+l+'</text>'});
    });
    s+='</svg><div class="tp-lg2">'+series.map(function(se){return '<span><i style="background:'+se.c+'"></i>'+se.n+'</span>'}).join('')+' · '+unid+'</div>';
    el.innerHTML=s;
  }
  function graficos(){
    var cl=['Construído ou|solo exposto','Vegetação|rala ou mista','Vegetação|média','Vegetação|densa'];
    barras($('tp-c1'),cl,[
      {n:'Verão',c:COR.verao,v:R.faixas_ndvi.verao.map(function(x){return x.lst_media})},
      {n:'Inverno',c:COR.inverno,v:R.faixas_ndvi.inverno.map(function(x){return x.lst_media})}],'média em °C');
    var fx=['até 150 m','150 a 600 m','mais de 600 m'];
    function dens(k){var o=R.estratificado[k][3],ks=Object.keys(o).filter(function(a){return a!=='classe'});return ks.map(function(a){return o[a].lst})}
    barras($('tp-c2'),fx,[{n:'Verão',c:COR.verao,v:dens('verao')},{n:'Inverno',c:COR.inverno,v:dens('inverno')}],'vegetação densa, média em °C, por distância até o rio');
  }
})();
