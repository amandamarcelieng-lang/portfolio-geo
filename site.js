(function(){
  document.documentElement.classList.add('js');
  var els=document.querySelectorAll('.card,.proj,.cta,.about,.map-card');
  els.forEach(function(e){e.classList.add('reveal')});
  if('IntersectionObserver' in window){
    var io=new IntersectionObserver(function(es){es.forEach(function(x){if(x.isIntersecting){x.target.classList.add('in');io.unobserve(x.target)}})},{threshold:.12});
    els.forEach(function(e){io.observe(e)});
    var links={};document.querySelectorAll('.menu a').forEach(function(a){links[a.getAttribute('href').slice(1)]=a});
    var so=new IntersectionObserver(function(es){es.forEach(function(x){if(x.isIntersecting){Object.keys(links).forEach(function(k){links[k].classList.toggle('on',k===x.target.id)})}})},{rootMargin:'-45% 0px -50% 0px'});
    Object.keys(links).forEach(function(k){var s=document.getElementById(k);if(s)so.observe(s)});
  }else{els.forEach(function(e){e.classList.add('in')})}
})();
