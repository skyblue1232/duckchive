/**
 * @duckchive/design — 덕카이브 디자인 시스템
 *
 *   import '@duckchive/design/styles.css'            // 토큰 + 베이스 + 컴포넌트 스타일
 *   import { PxButton, PxCard, installDesign } from '@duckchive/design'
 */
import PxAppShell from './components/PxAppShell.vue'
import PxAvatar from './components/PxAvatar.vue'
import PxButton from './components/PxButton.vue'
import PxCard from './components/PxCard.vue'
import PxCheck from './components/PxCheck.vue'
import PxChip from './components/PxChip.vue'
import PxEmpty from './components/PxEmpty.vue'
import PxField from './components/PxField.vue'
import PxHost from './components/PxHost.vue'
import PxIcon from './components/PxIcon.vue'
import PxListRow from './components/PxListRow.vue'
import PxMascot from './components/PxMascot.vue'
import PxNavBar from './components/PxNavBar.vue'
import PxProgress from './components/PxProgress.vue'
import PxSegmented from './components/PxSegmented.vue'
import PxSheet from './components/PxSheet.vue'
import PxSkeleton from './components/PxSkeleton.vue'
import PxStamp from './components/PxStamp.vue'
import PxThemeToggle from './components/PxThemeToggle.vue'
import PxToggle from './components/PxToggle.vue'

export { feedback, usePxConfirm, usePxToast } from './feedback.js'
export { theme, isDark, setTheme, toggleTheme, initTheme } from './theme.js'
export { SPRITES } from './sprites.js'

export const components = {
  PxAppShell, PxAvatar, PxButton, PxCard, PxCheck, PxChip, PxEmpty, PxField, PxHost, PxIcon, PxListRow, PxMascot,
  PxNavBar, PxProgress, PxSegmented, PxSheet, PxSkeleton, PxStamp, PxThemeToggle, PxToggle,
}

export function installDesign(app) {
  for (const [name, c] of Object.entries(components)) app.component(name, c)
}

export {
  PxAppShell, PxAvatar, PxButton, PxCard, PxCheck, PxChip, PxEmpty, PxField, PxHost, PxIcon, PxListRow, PxMascot,
  PxNavBar, PxProgress, PxSegmented, PxSheet, PxSkeleton, PxStamp, PxThemeToggle, PxToggle,
}
