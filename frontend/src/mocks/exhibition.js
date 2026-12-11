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
