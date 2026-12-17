// SPDX-License-Identifier: MIT
import { createPrivateKey, createPublicKey, generateKeyPairSync, randomUUID } from 'node:crypto'
import { readFileSync } from 'node:fs'
import jwt from 'jsonwebtoken'

const issuer = process.env.JWT_ISSUER || 'juice-shop-api'
const audience = process.env.JWT_AUDIENCE || 'juice-shop-web'

function keys () {
  const priv = process.env.JWT_PRIVATE_KEY_PATH
  const pub = process.env.JWT_PUBLIC_KEY_PATH
  if (priv && pub) {
    const privateKey = createPrivateKey(readFileSync(priv))
    const publicKey = createPublicKey(readFileSync(pub))
    if (privateKey.asymmetricKeyType !== 'rsa' || (privateKey.asymmetricKeyDetails?.modulusLength ?? 0) < 2048 ||
      !createPublicKey(privateKey).equals(publicKey)) throw new Error('Invalid JWT key pair')
    return { privateKey, publicKey }
  }
  if (priv || pub || process.env.NODE_ENV === 'production') throw new Error('Both JWT key paths are required')
  // An isolated lab process starts with a fresh, memory-only key pair.
  return generateKeyPairSync('rsa', { modulusLength: 3072 })
}

const pair = keys()
export const publicKey = pair.publicKey.export({ type: 'spki', format: 'pem' }).toString()
const purpose = ['totp_setup_secret', 'password_valid_needs_second_factor_token']
export function authorize (input: any = {}, secondFactor = false): string {
  const ephemeral = purpose.includes(input.type)
  let claims: object
  if (ephemeral) {
    claims = { type: input.type, userId: input.userId, secret: input.secret }
  } else {
    const data = input.data
    if (!data?.id || (data.role === 'admin' && !secondFactor)) throw new Error('Unverified principal')
    const { id, email, role, deluxeToken } = data
    claims = { type: 'access', data: { id, email, role, deluxeToken }, bid: input.bid, amr: secondFactor ? ['pwd', 'otp'] : ['pwd'] }
  }
  return jwt.sign(claims, pair.privateKey, { algorithm: 'RS256', issuer, audience,
    expiresIn: ephemeral ? '5m' : '6h', jwtid: randomUUID() })
}

function checked (token: unknown, kind: string): jwt.JwtPayload | undefined {
  if (typeof token !== 'string' || !token) return
  try {
    const value = jwt.verify(token, pair.publicKey, {
      algorithms: ['RS256'], issuer, audience, maxAge: kind === 'access' ? '6h' : '5m'
    })
    if (typeof value !== 'object' || value.type !== kind ||
      typeof value.exp !== 'number' || typeof value.iat !== 'number' ||
      value.iat > Math.floor(Date.now() / 1000) + 30 || value.exp <= value.iat) return
    return value
  } catch {
    return undefined
  }
}

export function verifyAccessToken (token: unknown): jwt.JwtPayload | undefined {
  const v = checked(token, 'access')
  if (!v?.data?.id || !Array.isArray(v.amr) || !v.amr.includes('pwd')) return
  if (v.data.role === 'admin' && !v.amr.includes('otp')) return
  return v
}

export function verifyTemporary (token: unknown, kind: string) {
  return purpose.includes(kind) ? checked(token, kind) : undefined
}
