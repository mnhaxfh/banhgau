import { defineConfig } from '@playwright/test'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const baseURL = 'http://127.0.0.1:5183'
const python = process.platform === 'win32' ? '.venv-web\\Scripts\\python.exe' : 'python'
const folder = process.env.BANHGAU_TEST_DIRECTORY ?? mkdtempSync(join(tmpdir(), 'banhgau-e2e-'))
process.env.BANHGAU_TEST_DIRECTORY = folder

export default defineConfig({
  testDir: './tests',
  workers: 1,
  globalTeardown: './tests/cleanup.ts',
  use: { baseURL, browserName: 'chromium', trace: 'retain-on-failure' },
  webServer: {
    command: `${python} -B -m scripts.run_web --port 5183 --api-port 8776`,
    cwd: fileURLToPath(new URL('..', import.meta.url)),
    url: `${baseURL}/api/health`,
    env: { BANHGAU_WEB_PROFILE: join(folder, 'profile'), BANHGAU_WEB_EMPTY: '1' },
    reuseExistingServer: false,
    timeout: 45_000,
  },
})
