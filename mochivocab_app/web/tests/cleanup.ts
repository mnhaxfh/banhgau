import { rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { basename, dirname, resolve } from 'node:path'

export default async function cleanup() {
  const folder = process.env.BANHGAU_TEST_DIRECTORY
  if (!folder) return
  const target = resolve(folder)
  if (dirname(target) === resolve(tmpdir()) && /^banhgau-e2e-[a-z\d]+$/i.test(basename(target))) {
    await rm(target, { recursive: true, force: true, maxRetries: 6, retryDelay: 150 })
  }
}
