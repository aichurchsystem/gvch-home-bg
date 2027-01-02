/* 글로벌비전교회 교회 연혁 — 항목별 사진 자리 · 항목 글 고치기 · 큰 사진 보기 (2027-01-02)
   history-YYYY.html 의 각 연혁 항목(li[data-hkey]) 안 <div class="hitem-ph" data-ph="항목키"> 에
   서버(gvch-home-api)의 항목별 사진을 읽어 그린다. 사진이 없는 항목은 작은 「사진 준비 중」 표시만 남긴다.
   - 항목을 누르면 그 항목의 사진을 크게 보여 준다(사진이 없으면 관리자만 「사진 고르기」 창이 열린다).
   - 마스터(admin.html 「이 컴퓨터에서 계속 로그인」 또는 이 창의 관리자 로그인)로 들어와 있으면
     항목마다 「사진 추가」·「사진 바꾸기」·「지우기」·설명 고치기가 나타난다.
   - 서버의 historyEdits 로 항목의 날짜·분류·제목·내용 글이 고쳐져 있으면 그 글로 바꿔 보여 준다.
   서버: https://api.gvchurch.kr/api — historyPhotos · historyEdits · historyPhotoSave · historyPhotoDelete */
(function () {
  'use strict';
  var API = 'https://api.gvchurch.kr/api';
  var SESS_KEY = 'gvch_adm_sess';
  var KEEP_KEY = 'gvch_adm_keep';
  var PHOTO_MAX = 8 * 1000 * 1000;            /* 서버 한도 8MB */
  var MAX_W = 1600;                            /* 올릴 때 긴 변 기준 줄이는 폭 */
  var items = Array.prototype.slice.call(document.querySelectorAll('li[data-hkey]'));
  var slots = Array.prototype.slice.call(document.querySelectorAll('.hitem-ph[data-ph]'));
  if (!slots.length) return;

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function $(s, c) { return (c || document).querySelector(s); }

  /* ---------------- 마스터 로그인 확인 (admin.html · board.html 과 같은 저장소) ---------------- */
  function masterToken() {
    try {
      var a = JSON.parse(sessionStorage.getItem(SESS_KEY) || 'null');
      if (a && a.token && a.role === 'master') return a.token;
    } catch (e) {}
    try {
      var k = JSON.parse(localStorage.getItem(KEEP_KEY) || 'null');
      if (k && k.token && k.role === 'master') return k.token;
    } catch (e) {}
    return '';
  }
  var TOKEN = masterToken();
  var isMaster = !!TOKEN;

  var PHOTOS = {};       /* key → { url, cap, updatedAt, ... } */
  var EDITS = {};        /* key → { date, cat, title, desc } */
  var byKey = {};
  items.forEach(function (li) { byKey[li.getAttribute('data-hkey')] = li; });

  function fullUrl(u) {
    if (!u) return '';
    if (/^https?:/i.test(u)) return u;
    return API.replace(/\/api\/?$/, '') + (u.charAt(0) === '/' ? u : '/' + u);
  }
  function photoUrl(it) { return fullUrl(it.url) + (it.url && it.url.indexOf('?') >= 0 ? '&' : '?') + 'v=' + (it.updatedAt || 0); }

  function apiGet(action) {
    return fetch(API + '?action=' + action + '&_=' + Date.now(), { cache: 'no-store' })
      .then(function (r) { return r.json(); });
  }
  function apiPost(payload) {
    var body = JSON.stringify(payload);
    return fetch(API, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: body })
      .then(function (r) { return r.text(); })
      .then(function (t) { try { return JSON.parse(t); } catch (e) { throw new Error('서버 응답을 읽지 못했습니다.'); } })
      .catch(function (e) { if (e && e.name === 'TypeError') throw new Error('서버에 연결하지 못했습니다. 잠시 뒤 다시 시도해 주세요.'); throw e; });
  }

  /* ---------------- 항목 글 고치기 반영 (날짜·분류·제목·내용) ---------------- */
  function itemParts(li) {
    return {
      hd: li.querySelector('.hd'),
      hc: li.querySelector('.hc'),
      st: li.querySelector('strong'),
      p: li.querySelector(':scope > p')
    };
  }
  function applyEdits() {
    items.forEach(function (li) {
      var key = li.getAttribute('data-hkey');
      var e = EDITS[key];
      if (!e) return;
      var q = itemParts(li);
      if (q.hd && e.date) q.hd.textContent = e.date;
      if (q.hc) {
        q.hc.textContent = e.cat || '';
        q.hc.style.display = e.cat ? '' : 'none';
      }
      if (q.st && e.title) q.st.textContent = e.title;
      if (e.desc) {
        if (!q.p && q.st) {
          q.p = document.createElement('p');
          q.st.insertAdjacentElement('afterend', q.p);
        }
        if (q.p) q.p.textContent = e.desc;
      } else if (q.p) {
        q.p.parentNode.removeChild(q.p);
      }
    });
  }

  /* ---------------- 항목별 사진 자리 그리기 ---------------- */
  function itemTitle(li) {
    var st = li.querySelector('strong');
    return st ? st.textContent.trim() : '';
  }
  function slotHtml(li, key) {
    var ph = PHOTOS[key];
    var title = itemTitle(li);
    if (ph) {
      var src = photoUrl(ph);
      var cap = ph.cap || '';
      return '<figure class="hip-fig">' +
        '<button type="button" class="hip-open" data-hact="open" aria-label="' + esc((cap || title || '연혁') + ' 사진 크게 보기') + '">' +
          '<span class="hip-imgwrap"><img src="' + esc(src) + '" alt="' + esc(cap || (title + ' 사진')) + '" loading="lazy">' +
          '<span class="hip-zoom" aria-hidden="true">크게 보기</span></span>' +
        '</button>' +
        (cap ? '<figcaption>' + esc(cap) + '</figcaption>' : '') +
        (isMaster
          ? '<div class="hip-adm">' +
              '<button type="button" class="hip-btn" data-hact="change">사진 바꾸기</button>' +
              '<button type="button" class="hip-btn del" data-hact="del">지우기</button>' +
            '</div>'
          : '') +
        '</figure>';
    }
    if (isMaster) {
      return '<div class="hip-addrow"><button type="button" class="hip-btn add" data-hact="add">＋ 사진 추가</button>' +
        '<span class="hip-addnote">이 항목의 사진이 아직 없습니다</span></div>';
    }
    return '<span class="hip-empty">사진 준비 중</span>';
  }
  function renderSlot(el) {
    var key = el.getAttribute('data-ph');
    var li = byKey[key];
    if (!li) return;
    el.innerHTML = slotHtml(li, key);
    el.className = 'hitem-ph' + (PHOTOS[key] ? ' has-photo' : '') + (isMaster ? ' is-adm' : '');
    if (PHOTOS[key] || isMaster) li.classList.add('hl-click');
    else li.classList.remove('hl-click');
  }
  function renderAllSlots() {
    slots.forEach(renderSlot);
  }

  /* ---------------- 큰 사진 보기 · 관리 창 ---------------- */
  var mKey = '';
  var modal, mKicker, mTitle, mBody, mMsg, mProg, mBar, mCapWrap, mCap, mActs, mFile;

  function buildModal() {
    modal = document.createElement('div');
    modal.className = 'hip-modal';
    modal.id = 'hipModal';
    modal.hidden = true;
    modal.innerHTML =
      '<div class="hip-back" data-hipclose></div>' +
      '<div class="hip-dlg" role="dialog" aria-modal="true" aria-labelledby="hipMTitle">' +
        '<button type="button" class="hip-x" data-hipclose aria-label="닫기">×</button>' +
        '<p class="hip-k" id="hipMKicker"></p>' +
        '<h2 class="hip-t" id="hipMTitle"></h2>' +
        '<div class="hip-body" id="hipMBody"></div>' +
        '<p class="hip-msg" id="hipMMsg" role="status" aria-live="polite"></p>' +
        '<div class="hip-prog" id="hipMProg" hidden><i id="hipMBar"></i></div>' +
        (isMaster
          ? '<label class="hip-capw" id="hipMCapWrap">사진 설명 <span>(사진 아래에 작게 붙습니다 · 160자까지)</span>' +
              '<input type="text" id="hipMCap" maxlength="160" placeholder="예) 2005년 4월, 박재용 목사 안수식" autocomplete="off"></label>'
          : '') +
        '<div class="hip-acts" id="hipMActs"></div>' +
        '<input type="file" id="hipMFile" accept="image/jpeg,image/png,image/webp,image/*" hidden>' +
      '</div>';
    document.body.appendChild(modal);
    mKicker = $('#hipMKicker', modal);
    mTitle = $('#hipMTitle', modal);
    mBody = $('#hipMBody', modal);
    mMsg = $('#hipMMsg', modal);
    mProg = $('#hipMProg', modal);
    mBar = $('#hipMBar', modal);
    mCapWrap = $('#hipMCapWrap', modal);
    mCap = $('#hipMCap', modal);
    mActs = $('#hipMActs', modal);
    mFile = $('#hipMFile', modal);
    mFile.addEventListener('change', onFilePicked);

    modal.addEventListener('click', function (ev) {
      var t = ev.target;
      if (t && t.closest && t.closest('[data-hipclose]')) { closeModal(); return; }
      var b = t && t.closest ? t.closest('[data-mact]') : null;
      if (!b) return;
      var act = b.getAttribute('data-mact');
      if (act === 'pick') pickPhoto();
      else if (act === 'del') deletePhoto();
      else if (act === 'cap') saveCaption();
      else if (act === 'close') closeModal();
    });
    document.addEventListener('keydown', function (ev) {
      if (modal.hidden) return;
      if (ev.key === 'Escape') { ev.preventDefault(); closeModal(); }
    });
  }

  function setMsg(s, kind) {
    mMsg.textContent = s || '';
    mMsg.className = 'hip-msg' + (kind ? ' ' + kind : '');
  }
  function setProg(on, pct) {
    mProg.hidden = !on;
    if (on) mBar.style.width = Math.max(0, Math.min(100, pct || 0)) + '%';
    else mBar.style.width = '0%';
  }
  function lockScroll(on) {
    document.documentElement.classList.toggle('hip-lock', !!on);
  }

  function renderModal() {
    var li = byKey[mKey];
    if (!li) return;
    var q = itemParts(li);
    var date = q.hd ? q.hd.textContent.trim() : '';
    var cat = q.hc && q.hc.style.display !== 'none' ? q.hc.textContent.trim() : '';
    mKicker.textContent = [date, cat].filter(Boolean).join(' · ');
    mTitle.textContent = itemTitle(li);
    var ph = PHOTOS[mKey];
    if (ph) {
      var cap = ph.cap || '';
      mBody.innerHTML = '<figure class="hip-mfig"><img src="' + esc(photoUrl(ph)) + '" alt="' + esc(cap || (itemTitle(li) + ' 사진')) + '">' +
        (!isMaster && cap ? '<figcaption>' + esc(cap) + '</figcaption>' : '') + '</figure>';
    } else if (isMaster) {
      mBody.innerHTML = '<div class="hip-noimg"><strong>아직 이 항목에는 사진이 없습니다</strong>' +
        '<span>아래 「사진 고르기」를 눌러 이 항목에 맞는 사진을 올려 주세요.<br>올리면 연혁 페이지 이 항목 자리에 바로 걸립니다.</span></div>';
    } else {
      mBody.innerHTML = '';
    }
    if (isMaster) {
      mCapWrap.hidden = !ph;
      if (ph) mCap.value = ph.cap || '';
      var h = '';
      if (ph) {
        h += '<button type="button" class="hip-btn pri" data-mact="pick">사진 바꾸기</button>';
        h += '<button type="button" class="hip-btn" data-mact="cap">설명 저장</button>';
        h += '<button type="button" class="hip-btn del" data-mact="del">사진 지우기</button>';
      } else {
        h += '<button type="button" class="hip-btn pri" data-mact="pick">사진 고르기</button>';
      }
      mActs.innerHTML = h;
    } else {
      mActs.innerHTML = '';
    }
  }

  function openModal(key) {
    mKey = key;
    if (!modal) buildModal();
    setMsg('');
    setProg(false);
    renderModal();
    modal.hidden = false;
    lockScroll(true);
    var x = $('.hip-x', modal); if (x) x.focus();
  }
  function closeModal() {
    if (!modal || modal.hidden) return;
    modal.hidden = true;
    lockScroll(false);
    mKey = '';
    setMsg('');
    setProg(false);
  }

  /* ---------------- 사진 고르기 → 줄이기 → 올리기 ---------------- */
  function pickPhoto() { if (!isMaster) return; mFile.value = ''; mFile.click(); }

  function prepImage(file) {
    return new Promise(function (resolve, reject) {
      if (!file) { reject(new Error('올릴 사진을 고르지 않았습니다.')); return; }
      if (!/^image\//.test(file.type || '')) { reject(new Error('사진 파일(JPG · PNG · WEBP)만 올릴 수 있습니다.')); return; }
      if (file.size > 30 * 1000 * 1000) { reject(new Error('사진이 너무 큽니다. 30MB 이하 사진을 골라 주세요.')); return; }
      var objUrl = URL.createObjectURL(file);
      var img = new Image();
      img.onload = function () {
        try {
          var w = img.naturalWidth, h = img.naturalHeight;
          var needShrink = (Math.max(w, h) > MAX_W) || file.size > 1.8 * 1000 * 1000 || !/^image\/(jpeg|png|webp)$/.test(file.type || '');
          if (!needShrink && file.size <= PHOTO_MAX) {
            var fr = new FileReader();
            fr.onload = function () {
              URL.revokeObjectURL(objUrl);
              var s = String(fr.result || '');
              resolve({ b64: s.slice(s.indexOf(',') + 1), bytes: file.size, name: file.name });
            };
            fr.onerror = function () { URL.revokeObjectURL(objUrl); reject(new Error('사진을 읽지 못했습니다.')); };
            fr.readAsDataURL(file);
            return;
          }
          var scale = Math.min(1, MAX_W / Math.max(w, h));
          var cw = Math.max(1, Math.round(w * scale)), ch = Math.max(1, Math.round(h * scale));
          var c = document.createElement('canvas');
          c.width = cw; c.height = ch;
          var ctx = c.getContext('2d');
          ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, cw, ch);   /* 투명 PNG 는 흰 바탕으로 */
          ctx.drawImage(img, 0, 0, cw, ch);
          URL.revokeObjectURL(objUrl);
          var dataUrl = c.toDataURL('image/jpeg', 0.86);
          var b64 = dataUrl.slice(dataUrl.indexOf(',') + 1);
          var bytes = Math.round(b64.length * 3 / 4);
          if (bytes > PHOTO_MAX) { reject(new Error('줄여도 사진이 8MB를 넘습니다. 더 작은 사진을 골라 주세요.')); return; }
          resolve({ b64: b64, bytes: bytes, name: file.name });
        } catch (e) {
          URL.revokeObjectURL(objUrl);
          reject(new Error('사진을 준비하지 못했습니다.'));
        }
      };
      img.onerror = function () { URL.revokeObjectURL(objUrl); reject(new Error('사진 파일을 열지 못했습니다. 다른 사진을 골라 주세요.')); };
      img.src = objUrl;
    });
  }

  function xhrSave(payload, onProg) {
    return new Promise(function (resolve, reject) {
      var xhr = new XMLHttpRequest();
      xhr.open('POST', API, true);
      xhr.setRequestHeader('Content-Type', 'application/json');
      xhr.upload.onprogress = function (ev) {
        if (ev.lengthComputable && onProg) onProg(Math.round(ev.loaded / ev.total * 100));
      };
      xhr.onload = function () {
        var r = null;
        try { r = JSON.parse(xhr.responseText); } catch (e) {}
        if (!r) { reject(new Error('서버 응답을 읽지 못했습니다.')); return; }
        if (!r.ok) { reject(new Error(r.message || '저장하지 못했습니다.')); return; }
        resolve(r);
      };
      xhr.onerror = function () { reject(new Error('서버에 연결하지 못했습니다. 잠시 뒤 다시 시도해 주세요.')); };
      xhr.send(JSON.stringify(payload));
    });
  }

  function onFilePicked() {
    var f = mFile.files && mFile.files[0];
    if (!f || !mKey) return;
    var key = mKey;
    setMsg('사진을 준비하는 중…');
    setProg(true, 4);
    prepImage(f).then(function (prep) {
      if (mKey !== key) return;
      setMsg('올리는 중…');
      setProg(true, 10);
      return xhrSave({
        action: 'historyPhotoSave', token: TOKEN, key: key,
        cap: (mCap ? mCap.value.trim() : ''), data: prep.b64
      }, function (pct) {
        if (mKey !== key) return;
        setProg(true, 10 + Math.round(pct * 0.9));
        setMsg('올리는 중… ' + (10 + Math.round(pct * 0.9)) + '%');
      }).then(function (r) {
        PHOTOS[key] = r.item;
        setProg(false);
        renderAllSlots();
        if (mKey === key) { renderModal(); setMsg('사진을 올렸습니다.', 'ok'); }
        else setMsg('');
      });
    }).catch(function (e) {
      setProg(false);
      setMsg((e && e.message) || '사진을 올리지 못했습니다.', 'err');
    });
  }

  function saveCaption() {
    if (!isMaster || !mKey || !PHOTOS[mKey]) return;
    var key = mKey, cap = mCap ? mCap.value.trim() : '';
    setMsg('설명을 저장하는 중…');
    apiPost({ action: 'historyPhotoSave', token: TOKEN, key: key, cap: cap }).then(function (r) {
      if (!r || !r.ok) throw new Error((r && r.message) || '설명을 저장하지 못했습니다.');
      PHOTOS[key] = r.item;
      renderAllSlots();
      if (mKey === key) { renderModal(); setMsg('설명을 저장했습니다.', 'ok'); }
    }).catch(function (e) { setMsg((e && e.message) || '설명을 저장하지 못했습니다.', 'err'); });
  }

  function deletePhoto(key0) {
    var key = key0 || mKey;
    if (!isMaster || !key || !PHOTOS[key]) return;
    var li = byKey[key];
    var name = li ? itemTitle(li) : key;
    if (!window.confirm('「' + name + '」 항목의 사진을 지울까요?\n지우면 연혁 페이지에서 이 사진이 사라집니다.')) return;
    if (modal && !modal.hidden) setMsg('지우는 중…');
    apiPost({ action: 'historyPhotoDelete', token: TOKEN, key: key }).then(function (r) {
      if (!r || !r.ok) throw new Error((r && r.message) || '사진을 지우지 못했습니다.');
      delete PHOTOS[key];
      renderAllSlots();
      if (mKey === key && modal && !modal.hidden) closeModal();
    }).catch(function (e) {
      if (modal && !modal.hidden) setMsg((e && e.message) || '사진을 지우지 못했습니다.', 'err');
      else window.alert((e && e.message) || '사진을 지우지 못했습니다.');
    });
  }

  /* ---------------- 클릭 연결 ---------------- */
  document.addEventListener('click', function (ev) {
    var t = ev.target;
    if (!t || !t.closest) return;
    if (t.closest('.hip-modal')) return;
    var b = t.closest('[data-hact]');
    if (b) {
      var li0 = b.closest('li[data-hkey]');
      if (!li0) return;
      var key0 = li0.getAttribute('data-hkey');
      var act = b.getAttribute('data-hact');
      ev.preventDefault();
      ev.stopPropagation();
      if (act === 'open') { openModal(key0); return; }
      if (!isMaster) return;
      if (act === 'add' || act === 'change') { openModal(key0); pickPhoto(); return; }
      if (act === 'del') { deletePhoto(key0); return; }
      return;
    }
    if (t.closest('a')) return;
    var li = t.closest('li[data-hkey]');
    if (!li) return;
    var key = li.getAttribute('data-hkey');
    if (PHOTOS[key] || isMaster) { ev.preventDefault(); openModal(key); }
  });

  /* ---------------- 관리자 안내 띠 (마스터로 들어왔을 때만) ---------------- */
  function addAdmNote() {
    var page = document.querySelector('.hist-page');
    if (!page || !isMaster) return;
    var note = document.createElement('div');
    note.className = 'hist-admnote';
    note.innerHTML = '<b>관리자(마스터)로 로그인되어 있습니다.</b> 항목을 누르면 그 항목의 사진을 넣거나 바꿀 수 있습니다. ' +
      '글(날짜·분류·제목·내용)은 <a href="admin.html">관리자 화면 「교회 연혁」</a>에서 고칩니다. ' +
      '이 화면은 저장되지 않습니다 — <a href="admin.html">관리자 화면 열기</a>';
    var top = document.querySelector('.hist-top');
    if (top && top.parentNode) top.parentNode.insertBefore(note, top);
    else page.insertBefore(note, page.firstChild);
  }

  /* ---------------- 시작 ---------------- */
  function refresh() {
    renderAllSlots();
    if (modal && !modal.hidden) renderModal();
  }

  addAdmNote();

  Promise.all([
    apiGet('historyPhotos').catch(function () { return null; }),
    apiGet('historyEdits').catch(function () { return null; })
  ]).then(function (res) {
    var hp = res[0], he = res[1];
    if (hp && hp.ok && hp.items) {
      Object.keys(hp.items).forEach(function (k) { if (hp.items[k] && hp.items[k].url) PHOTOS[k] = hp.items[k]; });
    }
    if (he && he.ok && he.items) EDITS = he.items;
    applyEdits();
    refresh();
  }).catch(function () { refresh(); });

  /* 초기(서버 응답 전)에는 작은 「사진 준비 중」 그대로 — 관리자면 「사진 추가」 버튼을 먼저 보여 준다 */
  if (isMaster) renderAllSlots();
})();
