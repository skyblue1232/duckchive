// backend/.venv 의 파이썬으로 명령을 실행한다 (Windows: Scripts/python.exe, macOS/Linux: bin/python).
// 사용: node scripts/py.mjs -m pytest -q
import { spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const backend = join(dirname(fileURLToPath(import.meta.url)), '..', 'backend')
const py = [join(backend, '.venv', 'Scripts', 'python.exe'), join(backend, '.venv', 'bin', 'python')].find(existsSync)
if (!py) {
  console.error('backend/.venv 가 없어요. 먼저 실행하세요:\n  cd backend && python -m venv .venv && .venv/Scripts/pip install -r requirements.txt  (macOS/Linux: .venv/bin/pip)')
  process.exit(1)
}
const r = spawnSync(py, process.argv.slice(2), { cwd: backend, stdio: 'inherit', env: { ...process.env, PYTHONUTF8: '1' } })
process.exit(r.status ?? 1)
