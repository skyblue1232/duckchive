import { APP } from '@duckchive/config'

/** 인증 사진을 한 변 최대 APP.photoMaxEdge px 의 JPEG data URL 로 줄인다 (업로드 용량·개인정보(EXIF) 최소화). */
export function shrinkImage(file) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file)
    const img = new Image()
    img.onload = () => {
      const k = Math.min(1, APP.photoMaxEdge / Math.max(img.width, img.height))
      const c = document.createElement('canvas')
      c.width = Math.round(img.width * k)
      c.height = Math.round(img.height * k)
      c.getContext('2d').drawImage(img, 0, 0, c.width, c.height)   // 재인코딩하면 EXIF(위치 등)가 제거된다
      URL.revokeObjectURL(url)
      resolve(c.toDataURL('image/jpeg', 0.7))
    }
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error('이미지를 읽지 못했어요.')) }
    img.src = url
  })
}
