// format.js

// 화면에 보이는 글자를 만드는 작은 함수들

// '2026-12-21T14:18:43+09:00' -> '12월 21일'. 올해가 아니면 '2025년 12월 21일'
export const formatDate = function (isoText) {
  const date = new Date(isoText)
  const text = `${date.getMonth() + 1}월 ${date.getDate()}일`
  return date.getFullYear() === new Date().getFullYear() ? text : `${date.getFullYear()}년 ${text}`
}

// '2026-12-21' -> '12월 21일'. 올해가 아니면 '2025년 12월 21일'
// new Date('2026-12-21') 은 쓰지 않는다 // => 그 글자를 UTC 자정으로 읽어, 시간대가 느린 곳에서는 하루 전 날짜가 된다
export const formatDay = function (dayText) {
  const [year, month, day] = dayText.split('-').map(Number)
  const text = `${month}월 ${day}일`
  return year === new Date().getFullYear() ? text : `${year}년 ${text}`
}

// 작가 · 연도 -> 연도가 비면 가운뎃점 없이 작가만 (Met 데이터에 연도 없는 작품이 있다)
export const artworkMeta = function (artwork) {
  return [artwork.artist_name || '작가 미상', artwork.year].filter(Boolean).join(' · ')
}
