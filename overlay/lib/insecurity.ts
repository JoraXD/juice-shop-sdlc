/*
 * Copyright (c) 2014-2026 Bjoern Kimminich & the OWASP Juice Shop contributors.
 * SPDX-License-Identifier: MIT
 */

import crypto from 'node:crypto'
import { type Request, type Response, type NextFunction } from 'express'
import { type UserModel } from '@juice-shop/models/user'
import { verifyAccessToken } from './tokenPolicy'
export { publicKey, authorize, verifyAccessToken, verifyTemporary } from './tokenPolicy'
import sanitizeHtmlLib from 'sanitize-html'
import sanitizeFilenameLib from 'sanitize-filename'
import * as utils from './utils'

// @ts-expect-error FIXME no typescript definitions for z85 :(
import * as z85 from 'z85'

const membershipSecret = crypto.randomBytes(32)

interface ResponseWithUser {
  status?: string
  data: UserModel
  iat?: number
  exp?: number
  bid?: number
}

interface IAuthenticatedUsers {
  tokenMap: Record<string, ResponseWithUser>
  idMap: Record<string, string>
  put: (token: string, user: ResponseWithUser) => void
  get: (token?: string) => ResponseWithUser | undefined
  tokenOf: (user: UserModel) => string | undefined
  from: (req: Request) => ResponseWithUser | undefined
  updateFrom: (req: Request, user: ResponseWithUser) => any
}

export const hash = (data: string) => crypto.createHash('md5').update(data).digest('hex')
const answerKey = process.env.ANSWER_HMAC_KEY || (process.env.NODE_ENV === 'production' ? '' : crypto.randomBytes(32).toString('hex'))
if (answerKey.length < 32) throw new Error('Provide a protected ANSWER_HMAC_KEY of at least 32 characters')
export const hmac = (data: string) => crypto.createHmac('sha256', answerKey).update(data).digest('hex')

export const cutOffPoisonNullByte = (str: string) => {
  const nullByte = '%00'
  if (str.includes(nullByte)) {
    return str.substring(0, str.indexOf(nullByte))
  }
  return str
}

export const isAuthorized = () => (req: Request, res: Response, next: NextFunction) => {
  const user = authenticatedUsers.from(req)
  if (!user) { res.status(401).end(); return }
  res.locals.user = user
  next()
}
export const requireAdmin = () => (req: Request, res: Response, next: NextFunction) => {
  const claims = verifyAccessToken(utils.jwtFrom(req))
  if (claims?.data.role !== 'admin' || !claims.amr.includes('otp') ||
    authenticatedUsers.from(req)?.data.role !== 'admin') { res.status(403).end(); return }
  next()
}
export const denyAll = () => (_req: Request, res: Response, _next: NextFunction) => { res.status(403).end() }
export const verify = (token?: string) => Boolean(verifyAccessToken(token))
export const decode = (token?: string): any => verifyAccessToken(token)

export const sanitizeHtml = (html: string) => sanitizeHtmlLib(html)
export const sanitizeLegacy = (input = '') => input.replace(/<(?:\w+)\W+?[\w]/gi, '')
export const sanitizeFilename = (filename: string) => sanitizeFilenameLib(filename)
export const sanitizeSecure = (html: string): string => {
  const sanitized = sanitizeHtml(html)
  if (sanitized === html) {
    return html
  } else {
    return sanitizeSecure(sanitized)
  }
}

export const authenticatedUsers: IAuthenticatedUsers = {
  tokenMap: {},
  idMap: {},
  put: function (token: string, user: ResponseWithUser) {
    this.tokenMap[token] = user
    this.idMap[user.data.id] = token
  },
  get: function (token?: string) {
    if (!token) return undefined
    const raw = utils.unquote(token)
    const claims = verifyAccessToken(raw)
    const cached = this.tokenMap[raw]
    if (!claims || !cached || claims.data.id !== cached.data.id ||
      claims.data.role !== cached.data.role) return undefined
    return cached
  },
  tokenOf: function (user: UserModel) {
    return user ? this.idMap[user.id] : undefined
  },
  from: function (req: Request) {
    const token = utils.jwtFrom(req)
    return token ? this.get(token) : undefined
  },
  updateFrom: function (req: Request, user: ResponseWithUser) {
    const token = utils.jwtFrom(req)
    this.put(token, user)
  }
}

export function invalidateSessions (id: number) {
  for (const [token, session] of Object.entries(authenticatedUsers.tokenMap)) {
    if (session.data.id === id) delete authenticatedUsers.tokenMap[token]
  }
  delete authenticatedUsers.idMap[id]
}

export const userEmailFrom = ({ headers }: any) => {
  return headers ? headers['x-user-email'] : undefined
}

export const generateCoupon = (discount: number, date = new Date()) => {
  const coupon = utils.toMMMYY(date) + '-' + discount
  return z85.encode(coupon)
}

export const discountFromCoupon = (coupon?: string) => {
  if (!coupon) {
    return undefined
  }
  const decoded = z85.decode(coupon)
  if (decoded && (hasValidFormat(decoded.toString()) != null)) {
    const parts = decoded.toString().split('-')
    const validity = parts[0]
    if (utils.toMMMYY(new Date()) === validity) {
      const discount = parts[1]
      return parseInt(discount)
    }
  }
}

function hasValidFormat (coupon: string) {
  return coupon.match(/(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[0-9]{2}-[0-9]{2}/)
}

// vuln-code-snippet start redirectCryptoCurrencyChallenge redirectChallenge
export const redirectAllowlist = new Set([
  'https://github.com/juice-shop/juice-shop',
  'https://blockchain.info/address/1AbKfgvw9psQ41NbLi8kufDQTezwG8DRZm', // vuln-code-snippet vuln-line redirectCryptoCurrencyChallenge
  'https://explorer.dash.org/address/Xr556RzuwX6hg5EGpkybbv5RanJoZN17kW', // vuln-code-snippet vuln-line redirectCryptoCurrencyChallenge
  'https://etherscan.io/address/0x0f933ab9fcaaa782d0279c300d73750e1311eae6', // vuln-code-snippet vuln-line redirectCryptoCurrencyChallenge
  'http://shop.spreadshirt.com/juiceshop',
  'http://shop.spreadshirt.de/juiceshop',
  'https://www.stickeryou.com/products/owasp-juice-shop/794',
  'http://leanpub.com/juice-shop'
])

export function redirectDestination (input: unknown): string | undefined {
  if (typeof input !== 'string' || input.trim() !== input) return
  try {
    const url = new URL(input)
    if (url.username || url.password || url.search || url.hash) return
    for (const entry of redirectAllowlist) {
      const expected = new URL(entry)
      if (url.href === expected.href) return expected.href
    }
  } catch { return undefined }
}

export const isRedirectAllowed = (url: string) => redirectDestination(url) !== undefined

export const roles = {
  customer: 'customer',
  deluxe: 'deluxe',
  accounting: 'accounting',
  admin: 'admin'
}

export const deluxeToken = (email: string) => {
  const hmac = crypto.createHmac('sha256', membershipSecret)
  return hmac.update(email + roles.deluxe).digest('hex')
}

export const isAccounting = () => {
  return (req: Request, res: Response, next: NextFunction) => {
    const decodedToken = verify(utils.jwtFrom(req)) && decode(utils.jwtFrom(req))
    if (decodedToken?.data?.role === roles.accounting) {
      next()
    } else {
      res.status(403).json({ error: 'Malicious activity detected' })
    }
  }
}

export const isDeluxe = (req: Request) => {
  const decodedToken = verify(utils.jwtFrom(req)) && decode(utils.jwtFrom(req))
  return decodedToken?.data?.role === roles.deluxe && decodedToken?.data?.deluxeToken && decodedToken?.data?.deluxeToken === deluxeToken(decodedToken?.data?.email)
}

export const isCustomer = (req: Request) => {
  const decodedToken = verify(utils.jwtFrom(req)) && decode(utils.jwtFrom(req))
  return decodedToken?.data?.role === roles.customer
}

export const appendUserId = () => {
  return (req: Request, res: Response, next: NextFunction) => {
    try {
      const session = authenticatedUsers.from(req)
      if (!session) { res.status(401).end(); return }
      req.body ??= {}
      req.body.UserId = session.data.id
      next()
    } catch (error: unknown) {
      res.status(401).json({ status: 'error', message: utils.getErrorMessage(error) })
    }
  }
}

// Only a locally established session may be cached, never a decoded cookie.
export const updateAuthenticatedUsers = () => (_req: Request, _res: Response, next: NextFunction) => { next() }
