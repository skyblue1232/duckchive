// core-api 의 Gradle wrapper 로 명령을 실행한다 (Windows: gradlew.bat, macOS/Linux: ./gradlew). JDK 21 이상 필요.
// 사용: node scripts/gradle.mjs bootRun
import { spawnSync } from 'node:child_process'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const core = join(dirname(fileURLToPath(import.meta.url)), '..', 'core-api')
const win = process.platform === 'win32'
const r = spawnSync(win ? `"${join(core, 'gradlew.bat')}"` : './gradlew', process.argv.slice(2), { cwd: core, stdio: 'inherit', shell: win })
process.exit(r.status ?? 1)
