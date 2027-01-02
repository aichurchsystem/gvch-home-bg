# 교회 연혁 사진 자리 — `assets/history/`

`history-YYYY.html`（연도별 연혁 페이지）의 「YYYY년의 사진」 절에 사진을 넣는 규칙입니다.

## 1) 사진 파일 넣기
- 그 해 폴더를 만들어 이미지를 넣습니다: `assets/history/<연도>/파일이름.jpg`
  - 예: `assets/history/1997/1997-03-23-GV청소년선교회-설립.jpg`
  - 파일 이름 규칙: `연-월-일-내용` (한글·영문·숫자·하이픈 모두 됩니다. 공백은 하이픈으로)
  - 가로 사진을 권합니다(세로 사진은 최대 높이 620px 안에 맞춰 보입니다).
  - 크기는 폭 1600px 안팎, jpg 품질 80~85를 권합니다(페이지는 `loading="lazy"`로 읽습니다).

## 2) 자료 파일에 등록하기 — `admin-data/history-photos.js`
`window.HISTORY_PHOTOS` 안 그 해 배열에 `src`(파일 경로)와 `cap`(설명글, 없어도 됨)을 적습니다.

```js
window.HISTORY_PHOTOS = {
  "1997": [
    { "src": "assets/history/1997/1997-03-23-GV청소년선교회-설립.jpg", "cap": "1997. 3. 23 GV청소년선교회 설립" }
  ],
  ...
};
```

- **페이지를 다시 만들 필요는 없습니다.** 파일을 저장하고 새로고침하면 그 해 페이지에 바로 보입니다.
- 배열이 비어 있으면 「YYYY년에 대한 사진은 아직 없습니다」 안내가 보입니다.
- 사진을 누르면 원본 크기로 새 창에서 열립니다.

## 3) 연도 페이지 자체
`history-YYYY.html` 은 `about.html` 「교회 연혁」 탭에서 `tools/build_history_pages.py` 로 만든 것입니다.
연혁 내용을 고칠 때는 `about.html` 을 고친 뒤 다시 실행하세요:

```bash
python3 tools/build_history_pages.py
```

연도를 새로 열면(예: 2027년 연혁이 생기면) `about.html` 연도 칩과 함께 다시 실행하면 됩니다.
