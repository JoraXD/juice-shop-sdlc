/*
 * Copyright (c) 2014-2026 Bjoern Kimminich & the OWASP Juice Shop contributors.
 * SPDX-License-Identifier: MIT
 */

import vm from 'node:vm'

// libxml2-wasm is ESM-only and uses top-level await, so it can neither be
// statically imported nor require()'d from the CommonJS build output. The
// Function wrapper keeps this a native dynamic import() that tsc won't rewrite.
// eslint-disable-next-line no-new-func -- intentional: hides import() from tsc's CommonJS down-level transform
const dynamicImport = new Function('specifier', 'return import(specifier)') as (specifier: string) => Promise<any>
let libxml2Promise: Promise<any> | undefined

// No filesystem providers. Restrict the input to ordinary bounded documents.
export async function parseXmlString (data: string, timeoutMs = 2000): Promise<string> {
  if (typeof data !== 'string' || !data.trim() || Buffer.byteLength(data) > 1024 * 1024 ||
    data.includes(String.fromCharCode(0)) || /<!\s*(DOCTYPE|ENTITY)\b/i.test(data)) {
    throw new Error('Unsupported XML document')
  }
  libxml2Promise ??= dynamicImport('libxml2-wasm')
  const libxml2 = await libxml2Promise
  const flags = libxml2.ParseOption
  const option = flags.XML_PARSE_NONET | flags.XML_PARSE_NOBLANKS | flags.XML_PARSE_NOCDATA
  const sandbox = { libxml2, data, option }
  vm.createContext(sandbox)
  const doc = vm.runInContext('libxml2.XmlDocument.fromString(data, { option })', sandbox, { timeout: timeoutMs })
  try {
    return doc.toString()
  } finally {
    doc.dispose()
  }
}
