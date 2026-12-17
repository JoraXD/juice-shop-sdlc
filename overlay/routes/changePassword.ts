/*
 * Copyright (c) 2014-2026 Bjoern Kimminich & the OWASP Juice Shop contributors.
 * SPDX-License-Identifier: MIT
 */

import { type Request, type Response, type NextFunction } from 'express'
import { UserModel } from '../models/user'
import * as security from '../lib/insecurity'
import { evaluatePassword } from '../lib/passwordPolicy'

export function changePassword () {
  return async (req: Request, res: Response, next: NextFunction) => {
    try {
      const session = security.authenticatedUsers.from(req)
      if (!session) return res.status(401).end()
      const { current, new: candidate, repeat } = req.body ?? {}
      const decision = evaluatePassword(candidate)
      if (!decision.compliant || candidate !== repeat) return res.status(400).json({ error: 'Invalid new password' })
      const user = await UserModel.findByPk(session.data.id)
      if (!user || typeof current !== 'string' || !current || user.password !== security.hash(current)) {
        return res.status(401).end()
      }
      await user.update({ password: candidate })
      security.invalidateSessions(user.id)
      return res.json({ status: 'success' })
    } catch (error) {
      next(error)
    }
  }
}
