document.querySelector('#q3d button').addEventListener('click', function () {
  var en = document.documentElement.lang === 'en';
  var f = document.createElement('iframe');
  f.src = 'estudos/hidrologia-joao-mendes/3d/index.html?embed=1' + (en ? '&lang=en' : '');
  f.title = en ? '3D model of the João Mendes river basin' : 'Modelo 3D da bacia do rio João Mendes';
  document.getElementById('q3d').replaceChildren(f);
});
