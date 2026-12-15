(function(){
  var D=window.HID;
  if(!D||!window.L)return;

  /* ---------- SIRGAS 2000 / UTM 23S <-> lat/lon (series de Kruger, erro < 1 mm) ---------- */
  var A_=6378137,F_=1/298.257223563,N_=F_/(2-F_),K0=0.9996,E0=500000,N0=10000000,L0=-45*Math.PI/180;
  var AA=A_/(1+N_)*(1+N_*N_/4+N_*N_*N_*N_/64);
  var al=[N_/2-2*N_*N_/3+5*N_*N_*N_/16,13*N_*N_/48-3*N_*N_*N_/5,61*N_*N_*N_/240];
  var be=[N_/2-2*N_*N_/3+37*N_*N_*N_/96,N_*N_/48+N_*N_*N_/15,17*N_*N_*N_/480];
  var de=[2*N_-2*N_*N_/3-2*N_*N_*N_,7*N_*N_/3-8*N_*N_*N_/5,56*N_*N_*N_/15];
  function atanh(x){return .5*Math.log((1+x)/(1-x))}
  function toUTM(lat,lon){
    var p=lat*Math.PI/180,l=lon*Math.PI/180-L0,s=Math.sin(p),q=2*Math.sqrt(N_)/(1+N_);
    var t=Math.sinh(atanh(s)-q*atanh(q*s)),xi=Math.atan2(t,Math.cos(l)),eta=atanh(Math.sin(l)/Math.sqrt(1+t*t));
    var X=xi,Y=eta;for(var j=1;j<=3;j++){X+=al[j-1]*Math.sin(2*j*xi)*Math.cosh(2*j*eta);Y+=al[j-1]*Math.cos(2*j*xi)*Math.sinh(2*j*eta)}
    return [E0+K0*AA*Y,N0+K0*AA*X];
  }
  function toLL(e,n){
    var xi=(n-N0)/(K0*AA),eta=(e-E0)/(K0*AA),X=xi,Y=eta;
    for(var j=1;j<=3;j++){X-=be[j-1]*Math.sin(2*j*xi)*Math.cosh(2*j*eta);Y-=be[j-1]*Math.cos(2*j*xi)*Math.sinh(2*j*eta)}
    var chi=Math.asin(Math.sin(X)/Math.cosh(Y)),p=chi;
    for(j=1;j<=3;j++)p+=de[j-1]*Math.sin(2*j*chi);
    var l=L0+Math.atan2(Math.sinh(Y),Math.cos(X));
    return [p*180/Math.PI,l*180/Math.PI];
  }

  /* ---------- geometria (em metros, UTM) ---------- */
  function segDist(px,py,ax,ay,bx,by){
    var dx=bx-ax,dy=by-ay,L2=dx*dx+dy*dy,t=L2?((px-ax)*dx+(py-ay)*dy)/L2:0;t=t<0?0:t>1?1:t;
    var cx=ax+t*dx,cy=ay+t*dy;return {d:Math.hypot(px-cx,py-cy),x:cx,y:cy};
  }
  function nearest(x,y){
    var best={d:1e12,i:-1,x:0,y:0},within250=0,within500=0,len500=0;
    D.lines.forEach(function(l,i){
      var hit=1e12;
      for(var j=2;j<l.length;j+=2){
        var r=segDist(x,y,l[j-2],l[j-1],l[j],l[j+1]);
        if(r.d<best.d)best={d:r.d,i:i,x:r.x,y:r.y};
        if(r.d<hit)hit=r.d;
        if(r.d<500){var sl=Math.hypot(l[j]-l[j-2],l[j+1]-l[j-1]);len500+=sl*(r.d<500?1:0)}
      }
      if(hit<250)within250++;if(hit<500)within500++;
    });
    best.n250=within250;best.n500=within500;best.len500=len500;return best;
  }
  function inRings(x,y,rings){
    var inside=false;
    rings.forEach(function(r){
      var c=false;
      for(var i=0,j=r.length-2;i<r.length;j=i,i+=2){
        var xi=r[i],yi=r[i+1],xj=r[j],yj=r[j+1];
        if(((yi>y)!==(yj>y))&&(x<(xj-xi)*(y-yi)/(yj-yi)+xi))c=!c;
      }
      if(c)inside=!inside;
    });
    return inside;
  }
  function nearestBacia(x,y){
    var l=D.bacias.map(function(q){return {b:q,d:Math.hypot(q.e-x,q.n-y)}}).sort(function(a,c){return a.d-c.d});
    return {b:l[0].b,d:l[0].d,dois:l.slice(0,2)};
  }
  var BB=D.bbox;
  function inFrame(x,y){return x>=BB[0]-1500&&x<=BB[2]+1500&&y>=BB[1]-1500&&y<=BB[3]+1500}

  /* ---------- mapa ---------- */
  var map=L.map('cs-map',{zoomControl:false,preferCanvas:false,minZoom:10,maxZoom:19,tap:true}).setView([-22.9,-43.05],12);
  L.control.zoom({position:'topright'}).addTo(map);
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>'}).addTo(map);

  function ll(flat){var o=[];for(var i=0;i<flat.length;i+=2)o.push(toLL(flat[i],flat[i+1]));return o}
  var gHid=L.layerGroup().addTo(map),gBac=L.layerGroup().addTo(map),gRes=L.layerGroup().addTo(map),lineLayers=[];
  var casing=[];
  D.lines.forEach(function(l,i){
    var pts=ll(l);
    L.polyline(pts,{color:'#fff',weight:5,opacity:.85,interactive:false}).addTo(gHid);
    lineLayers[i]=L.polyline(pts,{color:'#0a84ff',weight:2.4,opacity:.95,interactive:false}).addTo(gHid);
  });
  D.bacias.forEach(function(q){
    var p=toLL(q.e,q.n),nome=q.nome.replace(/^Bacia (do|da|de) /,'');
    L.marker(p,{icon:L.divIcon({className:'cs-bac',html:'<span>'+nome+'</span>',iconSize:null}),keyboard:false,interactive:false}).addTo(gBac);
  });
  L.control.layers(null,{'Cursos d’água':gHid,'Nomes das bacias':gBac},{position:'topright',collapsed:true}).addTo(map);

  /* ---------- consulta ---------- */
  var $=function(id){return document.getElementById(id)};
  var out=$('cs-out'),last=null;
  function fmt(m){return m<1000?Math.round(m).toLocaleString('pt-BR')+' m':(m/1000).toLocaleString('pt-BR',{maximumFractionDigits:1})+' km'}
  function consultar(lat,lon,rotulo,mover){
    var u=toUTM(lat,lon),x=u[0],y=u[1],res={lat:lat,lon:lon,x:x,y:y,rotulo:rotulo||''};
    gRes.clearLayers();lineLayers.forEach(function(p){p.setStyle({color:'#0a84ff',weight:2.4})});
    if(!inFrame(x,y)){res.tipo='fora';show(res);marker(lat,lon);if(mover)map.setView([lat,lon],Math.max(map.getZoom(),12));return res}
    res.mar=inRings(x,y,D.ctx.mar);res.viz=!res.mar&&inRings(x,y,D.ctx.vizinhos);
    var n=nearest(x,y);res.n=n;res.bacia=nearestBacia(x,y);
    if(res.mar)res.tipo='mar';else if(res.viz)res.tipo='fora';
    else if(n.d<=30)res.tipo='dentro';else if(n.d<=80)res.tipo='perto';else res.tipo='longe';
    show(res);
    marker(lat,lon);
    if(res.tipo!=='mar'&&res.tipo!=='fora'){
      var np=toLL(n.x,n.y);
      L.circle([lat,lon],{radius:30,color:'#ff9f0a',weight:2,dashArray:'5 5',fillColor:'#ff9f0a',fillOpacity:.12,interactive:false}).addTo(gRes);
      L.circle([lat,lon],{radius:80,color:'#0a84ff',weight:1.5,dashArray:'2 6',fillOpacity:0,interactive:false}).addTo(gRes);
      L.polyline([[lat,lon],np],{color:'#ff9f0a',weight:3,interactive:false}).addTo(gRes);
      L.circleMarker(np,{radius:5,color:'#fff',weight:2,fillColor:'#ff9f0a',fillOpacity:1,interactive:false}).addTo(gRes);
      lineLayers[n.i].setStyle({color:'#ff9f0a',weight:3.5});lineLayers[n.i].bringToFront();
      if(mover){var b=L.latLngBounds([[lat,lon],np]).extend(L.latLng(lat,lon)).pad(.9);map.fitBounds(b,{maxZoom:17,animate:true})}
    }else if(mover)map.setView([lat,lon],Math.max(map.getZoom(),13));
    return res;
  }
  function marker(lat,lon){
    L.circleMarker([lat,lon],{radius:9,color:'#fff',weight:3,fillColor:'#0a84ff',fillOpacity:1,interactive:false}).addTo(gRes);
    history.replaceState(null,'','#'+lat.toFixed(5)+','+lon.toFixed(5));
  }
  var TXT={
    dentro:['Dentro da faixa de 30 m','O ponto está a menos de 30 m de um curso d’água do mapa. Pode haver APP aqui: confirme antes de qualquer obra.','warn'],
    perto:['Perto, dentro da margem de erro','Entre 30 e 80 m. O mapa tem precisão de dezenas de metros, então vale conferir no local.','warn2'],
    longe:['Longe da faixa de 30 m','Mais de 80 m do curso d’água mais próximo do mapa.','ok'],
    mar:['Área de mar, baía ou lagoa','Este ponto cai sobre água (baía, oceano ou lagoa) no mapa de contexto.','info'],
    fora:['Fora da área do mapa','Este ponto fica fora de Niterói ou do recorte do Mapa 6. A consulta cobre só o município.','gray']
  };
  function resumo(r){
    var t=[];
    t.push('Consulta de ponto em Niterói: '+r.lat.toFixed(5)+', '+r.lon.toFixed(5)+(r.rotulo?' ('+r.rotulo+')':''));
    if(r.n&&r.tipo!=='mar'&&r.tipo!=='fora'){
      t.push('Curso d’água mais próximo: a '+fmt(r.n.d)+' ('+TXT[r.tipo][0].toLowerCase()+').');
      t.push('Bacias com rótulo mais próximo: '+r.bacia.dois.map(function(q){return q.b.nome}).join('; ')+' (o mapa não traz os limites das bacias).');
    }else t.push(TXT[r.tipo][0]+'.');
    t.push('Fonte: hidrografia do Mapa 6 do Plano Diretor de Niterói (2019). Resultado indicativo, com precisão de figura de mapa (dezenas de metros). Não substitui levantamento nem consulta formal à Prefeitura.');
    t.push(location.origin+location.pathname+'#'+r.lat.toFixed(5)+','+r.lon.toFixed(5));
    return t.join('\n');
  }
  function show(r){
    last=r;var T=TXT[r.tipo],h='';
    h+='<div class="cs-chip '+T[2]+'"><i></i>'+T[0]+'</div>';
    if(r.n&&r.tipo!=='mar'&&r.tipo!=='fora'){
      h+='<div class="cs-big"><b>'+fmt(r.n.d)+'</b><span>até o curso d’água mais próximo</span></div>';
    }
    h+='<p class="cs-expl">'+T[1]+'</p>';
    if(r.n&&r.tipo!=='mar'&&r.tipo!=='fora'){
      h+='<ul class="cs-rows">'+
        '<li><span>Bacias com rótulo mais próximo</span><b>'+r.bacia.dois.map(function(q){return q.b.nome.replace(/^Bacia (do|da|de) /,'')}).join(' · ')+'</b><small>o mapa não traz os limites das bacias, só os nomes e a posição deles; use como pista, não como limite</small></li>'+
        '<li><span>Cursos d’água a menos de 250 m</span><b>'+r.n.n250+(r.n.n250===1?' trecho':' trechos')+'</b></li>'+
        '<li><span>Cursos d’água a menos de 500 m</span><b>'+r.n.n500+(r.n.n500===1?' trecho':' trechos')+'</b></li>'+
        '<li><span>Coordenadas (SIRGAS 2000 / UTM 23S)</span><b>E '+Math.round(r.x).toLocaleString('pt-BR')+' · N '+Math.round(r.y).toLocaleString('pt-BR')+'</b></li></ul>';
    }
    h+='<div class="cs-btns"><button type="button" id="cs-copy">Copiar resumo</button><button type="button" id="cs-link">Copiar link</button><button type="button" id="cs-print">Imprimir ficha</button></div>';
    h+='<p class="cs-note">Indicativo. A hidrografia vem de um mapa de planejamento e tem precisão de dezenas de metros; rios canalizados ou tamponados podem aparecer ou faltar. A largura do rio, que define a APP, não está no mapa. Não substitui levantamento topográfico nem consulta formal à Prefeitura.</p>';
    out.innerHTML=h;out.hidden=false;$('cs-empty').hidden=true;
    $('cs-copy').onclick=function(){copiar(resumo(r),this,'Resumo copiado')};
    $('cs-link').onclick=function(){copiar(location.href,this,'Link copiado')};
    $('cs-print').onclick=function(){window.print()};
    var pl=$('cs-pill');pl.hidden=false;pl.className='cs-pill '+T[2];
    pl.innerHTML=(r.n&&r.tipo!=='mar'&&r.tipo!=='fora'?'<b>'+fmt(r.n.d)+'</b><span>'+T[0]+'</span>':'<span>'+T[0]+'</span>')+'<em aria-hidden="true"></em>';
    pl.onclick=function(){out.scrollIntoView({behavior:'smooth',block:'start'})};
    $('cs-ficha-titulo').textContent=r.rotulo||('Ponto '+r.lat.toFixed(5)+', '+r.lon.toFixed(5));
  }
  function copiar(t,b,msg){
    var ok=function(){var o=b.textContent;b.textContent=msg;b.classList.add('ok');setTimeout(function(){b.textContent=o;b.classList.remove('ok')},1600)};
    if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(t).then(ok,function(){fb(t);ok()});else{fb(t);ok()}
  }
  function fb(t){var a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();try{document.execCommand('copy')}catch(e){}document.body.removeChild(a)}

  map.on('click',function(e){consultar(e.latlng.lat,e.latlng.lng,'',false)});

  /* busca por endereço (Nominatim / OpenStreetMap) */
  var form=$('cs-form'),q=$('cs-q'),list=$('cs-list'),msg=$('cs-msg');
  function setMsg(t){msg.textContent=t;msg.hidden=!t}
  form.addEventListener('submit',function(ev){
    ev.preventDefault();var v=q.value.trim();if(!v)return;list.innerHTML='';setMsg('Procurando...');
    var url='https://nominatim.openstreetmap.org/search?format=jsonv2&limit=6&countrycodes=br&accept-language=pt-BR&viewbox=-43.25,-22.78,-42.82,-23.05&q='+encodeURIComponent(/niter/i.test(v)?v:v+', Niterói, RJ');
    fetch(url).then(function(r){return r.json()}).then(function(rs){
      var k=rs.filter(function(x){return inFrame.apply(null,toUTM(+x.lat,+x.lon))});
      if(!k.length){setMsg(rs.length?'Achei só resultados fora de Niterói. Tente incluir o bairro.':'Não achei esse endereço. Tente o nome da rua e o bairro, ou toque no mapa.');return}
      setMsg('');
      if(k.length===1){pick(k[0]);return}
      k.forEach(function(x){var li=document.createElement('li'),b=document.createElement('button');b.type='button';b.textContent=x.display_name.split(', ').slice(0,4).join(', ');b.onclick=function(){pick(x);list.innerHTML=''};li.appendChild(b);list.appendChild(li)});
    }).catch(function(){setMsg('Não consegui buscar o endereço agora (sem internet ou serviço fora do ar). Toque no mapa para escolher o ponto.')});
  });
  function pick(x){consultar(+x.lat,+x.lon,x.display_name.split(', ').slice(0,3).join(', '),true)}

  $('cs-gps').addEventListener('click',function(){
    if(!navigator.geolocation){setMsg('Seu navegador não oferece localização.');return}
    setMsg('Pedindo sua localização...');
    navigator.geolocation.getCurrentPosition(function(p){setMsg('');consultar(p.coords.latitude,p.coords.longitude,'Minha localização',true)},function(){setMsg('Não consegui pegar sua localização. Toque no mapa para escolher o ponto.')},{enableHighAccuracy:true,timeout:12000});
  });
  [].forEach.call(document.querySelectorAll('[data-ex]'),function(b){
    b.addEventListener('click',function(){var p=b.dataset.ex.split(',');consultar(+p[0],+p[1],b.textContent.trim(),true)});
  });

  var m=location.hash.match(/^#(-?\d+\.?\d*),(-?\d+\.?\d*)$/);
  if(m)setTimeout(function(){consultar(+m[1],+m[2],'',true)},200);

  window.CONSULTA={toUTM:toUTM,toLL:toLL,nearest:nearest,consultar:consultar,map:map};
})();
