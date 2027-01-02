/* 글로벌비전교회 교회 연혁 — 연도별 사진 자리 (2027-01-02)
   admin-data/history-photos.js 의 window.HISTORY_PHOTOS[연도] = [{src, cap}, …] 를 읽어
   <div class="hphotos" data-year="YYYY"> 안에 사진을 그린다.
   자료가 없으면 HTML에 들어 있는 「사진은 아직 없습니다」 안내를 그대로 둔다. */
(function(){
  var box = document.getElementById('hphotos');
  if(!box) return;
  var year = box.getAttribute('data-year') || '';
  var all = window.HISTORY_PHOTOS || {};
  var list = Object.prototype.toString.call(all[year]) === '[object Array]' ? all[year] : [];
  list = list.filter(function(p){ return p && typeof p.src === 'string' && p.src; });
  if(!list.length) return;

  function esc(s){
    return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){
      return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];
    });
  }
  var html = '<div class="hp-grid">';
  for(var i = 0; i < list.length; i++){
    var p = list[i];
    var cap = p.cap ? '<figcaption>' + esc(p.cap) + '</figcaption>' : '';
    html += '<figure class="hp-item"><a href="' + esc(p.src) + '" target="_blank" rel="noopener"' +
            ' title="원본 크기로 보기"><img src="' + esc(p.src) + '" alt="' + esc(p.cap || (year + '년 교회 연혁 사진')) +
            '" loading="lazy">' + cap + '</a></figure>';
  }
  html += '</div>';
  box.innerHTML = html;
  box.className += ' has-photos';
})();
