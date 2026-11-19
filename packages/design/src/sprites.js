/**
 * 픽셀 스프라이트. 문자 1개 = 픽셀 1개.
 * 팔레트: . 투명 / k 잉크 / r 토마토 / g 잎 / w 흰색 / p 블러시 / P 하트 / y 별 / o 갈색 / l 라벤더 / G 사과 / m 민트 / c currentColor
 */
export const PALETTE = {
  k: 'var(--dk-ink-fixed, #2a2340)',
  r: '#ff5b4a', g: '#3dbe7a', w: '#ffffff', p: '#ff9fc4', P: '#ff5c8a', y: '#ffd84a',
  o: '#a06a3c', l: '#b8a6ff', G: '#8bd94f', m: '#3dbe7a', Y: '#fff0a8', c: 'currentColor',
}

const S = (rows) => rows

export const SPRITES = {
  // ───────── 일러스트 (컬러)
  tomato: S([
    '....gg..gg....',
    '...gggggggg...',
    '..kkkgggggkk..',
    '.kkrrrggrrrrkk',
    '.krrrrrrrrrrrk',
    'krwwrrrrrrrrrk',
    'krwrrrrrrrrrrk',
    'krrrkkrrrkkrrk',
    'krrrkkrrrkkrrk',
    'krpprrkkrrpprk',
    'krrrrrrrrrrrrk',
    '.krrrrrrrrrrk.',
    '..kkrrrrrrkk..',
    '....kkkkkk....',
  ]),
  tomatoWink: S([
    '....gg..gg....',
    '...gggggggg...',
    '..kkkgggggkk..',
    '.kkrrrggrrrrkk',
    '.krrrrrrrrrrrk',
    'krwwrrrrrrrrrk',
    'krwrrrrrrrrrrk',
    'krrrkkrrrrrrrk',
    'krrrkkrrkkkkrk',
    'krpprrkkrrpprk',
    'krrrrrrrrrrrrk',
    '.krrrrrrrrrrk.',
    '..kkrrrrrrkk..',
    '....kkkkkk....',
  ]),
  heart: S([
    '.kkkk.kkkk.',
    'kPwPPkPPPPk',
    'kPPPPPPPPPk',
    'kPPPPPPPPPk',
    '.kPPPPPPPk.',
    '..kPPPPPk..',
    '...kPPPk...',
    '....kPk....',
    '.....k.....',
  ]),
  star: S([
    '.....k.....',
    '....kyk....',
    '....kyk....',
    'kkkkyyykkkk',
    'kyyyyyyyyyk',
    '.kyyyyyyyk.',
    '..kyyyyyk..',
    '..kyyyyyk..',
    '.kyyykyyyk.',
    '.kyyk.kyyk.',
    '.kk.....kk.',
  ]),
  cat: S([
    'kk..........kk',
    'kyk........kyk',
    'kyykkkkkkkkyyk',
    'kyyyyyyyyyyyyk',
    'kyyyyyyyyyyyyk',
    'kyykyyyyyykyyk',
    'kyyyyyyppyyyyk',
    'kyyyyyyyyyyyyk',
    '.kyyyyyyyyyyk.',
    '..kkkkkkkkkk..',
  ]),
  apple: S([
    '.....o..mm..',
    '..kkkokkkkk.',
    '.kGGGGGGGGGk',
    'kGwGGGGGGGGk',
    'kGwGGGGGGGGk',
    'kGGGGGGGGGGk',
    'kGGGGGGGGGGk',
    'kGGGGGGGGGGk',
    '.kGGGGGGGGk.',
    '..kkGGGGkk..',
    '....kkkk....',
  ]),
  note: S([
    '..kkkkkkk.',
    '..klllllk.',
    '..kllllkk.',
    '..kl..kl..',
    '..kl..kl..',
    '..kl..kl..',
    'kkkl.kkkl.',
    'kllkkkllk.',
    'kkkk.kkkk.',
  ]),
  film: S([
    'kkkkkkkkkkkkkk',
    'kwkwkwkwkwkwkk',
    'kkkkkkkkkkkkkk',
    'kllllllllllllk',
    'kllllllllllllk',
    'kllllllllllllk',
    'kllllllllllllk',
    'kkkkkkkkkkkkkk',
    'kwkwkwkwkwkwkk',
    'kkkkkkkkkkkkkk',
  ]),
  dog: S([
    'oo........oo',
    'ook......koo',
    'ookwwwwwwkoo',
    'okwwwwwwwwko',
    'okwkwwwwkwko',
    'okwwwwwwwwko',
    'okwwwppwwwko',
    '.kwwwkkwwwk.',
    '.kwwwwwwwwk.',
    '..kkwwwwkk..',
    '....kkkk....',
  ]),
  plus: S([
    '..kkk..',
    '..kkk..',
    'kkkkkkk',
    'kkkkkkk',
    'kkkkkkk',
    '..kkk..',
    '..kkk..',
  ]),
  cup: S([
    '..k.k.k..',
    '.........',
    'kkkkkkkk.',
    'kwwwwwwkkk',
    'kwoooowk.k',
    'kwoooowk.k',
    'kwwwwwwkkk',
    '.kwwwwk...',
    '..kkkk....',
  ]),
  pinColor: S([
    '..kkkk..',
    '.kPPPPk.',
    'kPPwwPPk',
    'kPPwwPPk',
    'kPPPPPPk',
    '.kPPPPk.',
    '..kPPk..',
    '...kk...',
  ]),
  sparkle: S([
    '...c...',
    '...c...',
    '..ccc..',
    'ccccccc',
    '..ccc..',
    '...c...',
    '...c...',
  ]),

  // ───────── UI 아이콘 (currentColor, 8x8)
  home: S(['...cc...', '..cccc..', '.cccccc.', 'cccccccc', '.cc..cc.', '.cc..cc.', '.cc..cc.']),
  book: S(['ccccccc.', 'c.....c.', 'c.ccc.c.', 'c.....c.', 'c.ccc.c.', 'c.....c.', 'ccccccc.']),
  chat: S(['.cccccc.', 'cccccccc', 'cccccccc', 'cccccccc', '.cccccc.', '..cc....', '..c.....']),
  user: S(['..cccc..', '..cccc..', '..cccc..', '...cc...', '.cccccc.', 'cccccccc', 'cccccccc']),
  pin: S(['..cccc..', '.cccccc.', '.cc..cc.', '.cc..cc.', '.cccccc.', '..cccc..', '...cc...', '...c....']),
  camera: S(['..cccc..', 'cccccccc', 'cc.cc.cc', 'cc.cc.cc', 'cccccccc']),
  check: S(['........', '.......c', '......cc', 'c....cc.', 'cc..cc..', '.cccc...', '..cc....']),
  close: S(['cc....cc', '.cc..cc.', '..cccc..', '...cc...', '..cccc..', '.cc..cc.', 'cc....cc']),
  back: S(['....cc..', '...cc...', '..cc....', '.cc.....', '..cc....', '...cc...', '....cc..']),
  next: S(['..cc....', '...cc...', '....cc..', '.....cc.', '....cc..', '...cc...', '..cc....']),
  down: S(['........', 'cc....cc', '.cc..cc.', '..cccc..', '...cc...']),
  up: S(['...cc...', '..cccc..', '.cc..cc.', 'cc....cc']),
  trash: S(['..cccc..', 'cccccccc', '.c.cc.c.', '.c.cc.c.', '.c.cc.c.', '.cccccc.']),
  edit: S(['......cc', '.....ccc', '....ccc.', '...ccc..', '..ccc...', '.ccc....', 'ccc.....', 'cc......']),
  calendar: S(['.c....c.', 'cccccccc', 'c......c', 'c.c.c..c', 'c......c', 'c.c.c.cc', 'cccccccc']),
  clock: S(['..cccc..', '.c....c.', 'c..c...c', 'c..c...c', 'c..ccc.c', '.c....c.', '..cccc..']),
  send: S(['c.......', 'cc......', 'ccc.....', 'cccccccc', 'ccc.....', 'cc......', 'c.......']),
  share: S(['....cccc', '....c..c', 'cc..c...', 'c.c.....', 'cc.c....', '....c...', '....cccc'].map((r) => r.padEnd(8, '.')).slice(0, 7)),
  search: S(['.cccc...', 'c....c..', 'c....c..', 'c....c..', '.cccc...', '.....cc.', '......cc']),
  gear: S(['..c..c..', '.cccccc.', 'cc.cc.cc', '.cc..cc.', 'cc.cc.cc', '.cccccc.', '..c..c..']),
  bolt: S(['....cc..', '...cc...', '..cc....', '.cccccc.', '...cc...', '..cc....', '.cc.....']),
  flag: S(['cccccc..', 'cccccccc', 'cccccc..', 'c.......', 'c.......', 'c.......', 'c.......']),
  warn: S(['...cc...', '...cc...', '..c..c..', '..c..c..', '.c.cc.c.', '.c.cc.c.', 'cccccccc']),
  lock: S(['..cccc..', '.c....c.', '.c....c.', 'cccccccc', 'ccc..ccc', 'ccc..ccc', 'cccccccc']),
  globe: S(['..cccc..', '.c.cc.c.', 'c..cc..c', 'cccccccc', 'c..cc..c', '.c.cc.c.', '..cccc..']),
  sun: S(['c..c..c.', '..cccc..', '.cccccc.', 'cccccccc', '.cccccc.', '..cccc..', 'c..c..c.']),
  moon: S(['..cccc..', '.cc.....', 'cc......', 'cc......', 'cc....c.', '.cc..cc.', '..cccc..']),
  mail: S(['cccccccc', 'cc....cc', 'c.c..c.c', 'c..cc..c', 'c......c', 'c......c', 'cccccccc']),
  crown: S(['c..cc..c', 'cc.cc.cc', 'cccccccc', 'cccccccc', 'c.cccc.c', 'cccccccc', '........']),
  users: S(['.cc..cc.', 'c..cc..c', '.cc..cc.', '........', 'cccccccc', 'cc.cc.cc', 'cc.cc.cc']),
  bell: S(['...cc...', '..cccc..', '.cccccc.', '.cccccc.', '.cccccc.', 'cccccccc', '...cc...']),
  bookmark: S(['cccccccc', 'c......c', 'c......c', 'c......c', 'c..cc..c', 'c.c..c.c', 'cc....cc']),
  eye: S(['........', '..cccc..', '.c....c.', 'c..cc..c', '.c....c.', '..cccc..', '........']),
  reply: S(['..c.....', '.cc.....', 'cccccc..', '.cc...c.', '..c....c', '.......c', '.......c']),
  mountain: S(['...c....', '..ccc...', '..ccc.c.', '.ccccccc', '.ccccccc', 'cccccccc', 'cccccccc']),
  fire: S(['...c....', '..cc..c.', '..ccc.c.', '.cccccc.', 'ccc..ccc', 'cc....cc', '.cccccc.']),
  walk: S(['...cc...', '...cc...', '..cccc..', '.c.cc.c.', '...cc...', '..c..c..', '.cc..cc.']),
  bus: S(['.cccccc.', 'cccccccc', 'c.c..c.c', 'cccccccc', 'cccccccc', 'c.cccc.c', '.c....c.']),
  train: S(['..cccc..', '.cccccc.', '.c.cc.c.', '.cccccc.', '.cccccc.', '..c..c..', '.c....c.']),
  route: S(['cc......', 'cc..cccc', '....c...', '..ccc...', '..c.....', 'ccc..cc.', '.....cc.']),
  list: S(['cc.cccccc', 'cc.cccccc', '.........', 'cc.cccccc', 'cc.cccccc', '.........', 'cc.cccccc']),
}

export function spriteSize(name) {
  const rows = SPRITES[name]
  if (!rows) return [0, 0]
  return [Math.max(...rows.map((r) => r.length)), rows.length]
}

/** 같은 색이 이어진 픽셀을 한 개의 rect 로 묶는다. */
export function spriteRects(name) {
  const rows = SPRITES[name] || []
  const out = []
  rows.forEach((row, y) => {
    let x = 0
    while (x < row.length) {
      const ch = row[x]
      if (ch === '.' || ch === ' ') { x++; continue }
      let e = x
      while (e + 1 < row.length && row[e + 1] === ch) e++
      out.push({ x, y, w: e - x + 1, fill: PALETTE[ch] || PALETTE.k })
      x = e + 1
    }
  })
  return out
}
