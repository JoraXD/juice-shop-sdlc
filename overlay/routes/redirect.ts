/*
 * Copyright (c) 2014-2026 Bjoern Kimminich & the OWASP Juice Shop contributors.
 * SPDX-License-Identifier: MIT
 */

import { type Request, type Response, type NextFunction } from 'express'

import * as security from '../lib/insecurity'

export function performRedirect () {
  return ({ query }: Request, res: Response, _next: NextFunction) => {
    const target = security.redirectDestination(query.to)
    if (!target) {
      res.status(406).json({ error: 'Destination not allowed' })
      return
    }
    res.redirect(target)
  }
}
