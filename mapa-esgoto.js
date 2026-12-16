require(["esri/Map","esri/views/MapView","esri/layers/FeatureLayer","esri/layers/TileLayer","esri/Basemap"],
function(Map,MapView,FeatureLayer,TileLayer,Basemap){
  var D=window.ESGOTO, pairs=[];
  for(var k in D){pairs.push('"'+k.replace(/"/g,'\\"')+'":'+D[k][0]);}
  var dict='var d={'+pairs.join(',')+'};';
  var cls=dict+'var p=IIf(HasKey(d,$feature.tx_nome),d[$feature.tx_nome],-1);'+
    'When(p<0,"sem",p<60,"c1",p<80,"c2",p<95,"c3",p<99,"c4","c5")';
  function fill(c){return {type:"simple-fill",color:c,outline:{color:[255,255,255,0.9],width:0.8}};}
  var full=[];
  for(var k in D){full.push('"'+k.replace(/"/g,'\\"')+'":['+D[k].join(',')+']');}
  var fd='var d={'+full.join(',')+'};var v=IIf(HasKey(d,$feature.tx_nome),d[$feature.tx_nome],null);';
  var layer=new FeatureLayer({
    url:"https://services8.arcgis.com/TpaOLI1HCh5AcRQB/arcgis/rest/services/Grouplayer_camadas_agol/FeatureServer/0",
    outFields:["tx_nome","tx_regiao"],
    renderer:{type:"unique-value",valueExpression:cls,defaultSymbol:fill([200,206,214,0.6]),
      uniqueValueInfos:[{value:"c1",symbol:fill("#e8590c")},{value:"c2",symbol:fill("#f6b94a")},{value:"c3",symbol:fill("#cfe5f7")},{value:"c4",symbol:fill("#73b4ec")},{value:"c5",symbol:fill("#0a84ff")}]},
    opacity:0.88,
    popupTemplate:{title:"{tx_nome}",
      expressionInfos:[
        {name:"pct",expression:fd+'IIf(v==null,"sem dado",Text(v[0],"#,##0.0")+"%")'},
        {name:"dom",expression:fd+'IIf(v==null,"",Text(v[1],"#,##0"))'},
        {name:"sem",expression:fd+'IIf(v==null,"",Text(v[2],"#,##0"))'}],
      content:"<b>{expression/pct}</b> dos domicílios ligados à rede<br>{expression/dom} domicílios no bairro<br>{expression/sem} sem ligação à rede<br><small>Região {tx_regiao} · Censo 2022 (IBGE)</small>"}
  });
  var base=new Basemap({baseLayers:[new TileLayer({url:"https://services.arcgisonline.com/arcgis/rest/services/Canvas/World_Light_Gray_Base/MapServer"})]});
  var view=new MapView({container:"mapa",map:new Map({basemap:base,layers:[layer]}),center:[-43.08,-22.92],zoom:11,
    constraints:{minZoom:10,snapToZoom:false},popup:{dockEnabled:false,collapseEnabled:false},
    navigation:{mouseWheelZoomEnabled:false}});
  view.ui.move("zoom","top-right");
  function fim(){var e=document.getElementById("carregando");if(e)e.remove();}
  view.whenLayerView(layer).then(fim,fim);
  layer.when(function(){layer.queryExtent().then(function(r){view.goTo(r.extent.expand(1.05),{animate:false});});});
});
