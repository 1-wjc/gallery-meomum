// mocks/exhibition.js

// 임시 전시 데이터: API 명세 ② GET /api/v1/exhibitions/{id}/ 응답과 같은 모양
// => 백엔드 연동(WBS 4.8) 때 store.exhibition 으로 바꾸고 이 파일은 지운다
// 작품은 모두 Met Open Access 퍼블릭 도메인(isPublicDomain: true). 이미지는 backend/media/artworks/ 에 둔다
// 해설은 지어내지 않도록 안내 문구만 넣는다 (실제 해설은 AI 가 작품·작가 정보 안에서 생성)
const COMMENTARY = '임시 해설입니다. 백엔드와 연결하면 이 작품의 실제 해설로 바뀝니다.'

export const MOCK_EXHIBITION = {
  id: 1,
  title: '임시 전시',
  mood_keywords: ['고요', '피로', '침묵'],
  items: [
    {
      position: 1,
      role: 'empathy',
      commentary: COMMENTARY,
      artwork: {
        id: 436535,
        title: 'Wheat Field with Cypresses',
        artist_name: 'Vincent van Gogh',
        year: '1889',
        classification: 'Paintings',
        image_url: '/media/artworks/436535.jpg',
      },
    },
    {
      position: 2,
      role: 'empathy',
      commentary: COMMENTARY,
      artwork: {
        id: 436121,
        title: 'A Woman Seated beside a Vase of Flowers',
        artist_name: 'Edgar Degas',
        year: '1865',
        classification: 'Paintings',
        image_url: '/media/artworks/436121.jpg',
      },
    },
    {
      position: 3,
      role: 'transition',
      commentary: COMMENTARY,
      artwork: {
        id: 45434,
        title: 'Under the Wave off Kanagawa',
        artist_name: 'Katsushika Hokusai',
        year: 'ca. 1830–32',
        classification: 'Prints',
        image_url: '/media/artworks/45434.jpg',
      },
    },
    {
      position: 4,
      role: 'transition',
      commentary: COMMENTARY,
      artwork: {
        id: 436965,
        title: 'The Monet Family in Their Garden at Argenteuil',
        artist_name: 'Edouard Manet',
        year: '1874',
        classification: 'Paintings',
        image_url: '/media/artworks/436965.jpg',
      },
    },
    {
      position: 5,
      role: 'calm',
      commentary: COMMENTARY,
      artwork: {
        id: 435809,
        title: 'The Harvesters',
        artist_name: 'Pieter Bruegel the Elder',
        year: '1565',
        classification: 'Paintings',
        image_url: '/media/artworks/435809.jpg',
      },
    },
  ],
}

// ------------------------------------------------------------
// 전시 생성 흉내: API 명세 ① POST /api/v1/exhibitions/ 와 같은 결과를 돌려준다
// => 백엔드 연동(4.8) 때 스토어의 createExhibition 을 axios 요청으로 바꾸고 이 함수는 지운다
// ------------------------------------------------------------

const MOCK_DELAY_MS = 6000                // 실제 생성은 최대 20초 // => 스켈레톤이 보이도록 기다린다
export const MOCK_FAIL_MOOD = '실패 테스트'   // 이 문장을 보내면 503 실패 화면을 볼 수 있다

export const mockCreateExhibition = function (mood) {
  return new Promise((resolve, reject) => {
    setTimeout(() => {
      if (mood === MOCK_FAIL_MOOD) {
        // axios 에러와 같은 모양 { response: { status, data } }
        reject({
          response: {
            status: 503,
            data: { detail: 'AI 응답 실패', demo_exhibition_id: MOCK_EXHIBITION.id },
          },
        })
        return
      }
      resolve(MOCK_EXHIBITION)
    }, MOCK_DELAY_MS)
  })
}

// ------------------------------------------------------------
// 카드 생성 흉내: API 명세 ⑤ POST /api/v1/exhibitions/{id}/card/ 와 같은 결과를 돌려준다
// => 카드 API(3.4)·카드 한 줄 생성(2.8)이 나오면 스토어의 createCard 를 axios 요청으로 바꾸고 이 함수는 지운다
// ------------------------------------------------------------

const MOCK_CARD_DELAY_MS = 1500
// 카드 한 줄은 AI 가 작품 정보와 분위기 키워드로 만든다. 임시 문장은 작품에 대한 사실을 지어내지 않는다
const MOCK_CARD_LINE = '오늘, 이 작품 앞에 잠시 머물렀다'

export const mockCreateCard = function (exhibitionId, artworkId) {
  return new Promise((resolve, reject) => {
    setTimeout(() => {
      const item = MOCK_EXHIBITION.items.find(each => each.artwork.id === artworkId)
      if (!item) {
        reject({ response: { status: 400, data: { detail: '전시에 없는 작품' } } })
        return
      }
      const { id, title, artist_name, year, image_url } = item.artwork
      resolve({
        id: 1,
        exhibition_title: MOCK_EXHIBITION.title,
        line: MOCK_CARD_LINE,
        artwork: { id, title, artist_name, year, image_url },
      })
    }, MOCK_CARD_DELAY_MS)
  })
}
