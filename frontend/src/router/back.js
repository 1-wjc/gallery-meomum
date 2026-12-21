// router/back.js

// 로그인·회원가입을 마친 뒤 돌아갈 곳을 정한다
// 주소의 ?redirect=/artworks/345 를 읽고, 없으면 입장 화면으로 보낸다
export const backTarget = function (route) {
  const redirect = route.query.redirect
  // 우리 서비스 안의 경로만 받는다 // => 누가 만든 주소(?redirect=https://...)로 다른 사이트에 보내지 않게
  if (typeof redirect === 'string' && redirect.startsWith('/') && !redirect.startsWith('//')) {
    return redirect
  }
  return { name: 'EntranceView' }
}

// 로그인 화면으로 보낼 때 지금 보던 곳을 함께 넘긴다 -> { redirect: '/artworks/345' }
// 입장 화면에서 왔으면 넘기지 않는다 // => 주소가 깔끔하게 남는다
export const loginQuery = function (route) {
  if (!route.name || route.name === 'EntranceView') return {}
  // 로그인·회원가입 화면끼리 오갈 때는 처음 보던 곳을 그대로 넘긴다
  if (route.name === 'LoginView' || route.name === 'SignupView') return route.query
  return { redirect: route.fullPath }
}
