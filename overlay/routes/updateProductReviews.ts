/*
 * Copyright (c) 2014-2026 Bjoern Kimminich & the OWASP Juice Shop contributors.
 * SPDX-License-Identifier: MIT
 */

import { type Request, type Response, type NextFunction } from 'express'
import * as security from '../lib/insecurity'
import * as db from '../data/mongodb'

export function updateProductReviews () {
  return async (req: Request, res: Response, next: NextFunction) => {
    try {
      const actor = security.authenticatedUsers.from(req)?.data
      if (!actor?.email || !actor.id) return res.status(401).end()
      const { id, message, moderationReason } = req.body ?? {}
      if (typeof id !== 'string' || !id.trim() || id.length > 64 ||
        typeof message !== 'string' || !message.trim() || message.length > 500) {
        return res.status(400).end()
      }
      const row = await db.reviewsCollection.findOne({ _id: id })
      if (!row) return res.status(404).end()
      const author = row.authorId != null ? row.authorId === actor.id : row.author === actor.email
      if (!author && actor.role !== security.roles.admin) return res.status(403).end()
      if (!author && (typeof moderationReason !== 'string' || !moderationReason.trim() ||
        moderationReason.length > 300)) return res.status(400).end()
      const event = {
        actorId: actor.id, reviewId: id, basis: author ? 'author' : 'moderation',
        reason: author ? 'self-edit' : moderationReason.trim(),
        editedAt: new Date().toISOString(), policyVersion: 1
      }
      const ownership = row.authorId != null ? { authorId: row.authorId } : { author: row.author }
      const result = await db.reviewsCollection.update(
        { _id: id, ...ownership },
        { $set: { message }, $push: { editHistory: event } },
        { multi: false, upsert: false }
      )
      if (result.modified !== 1) return res.status(409).end()
      return res.json({ modified: 1 })
    } catch (err) {
      next(err)
    }
  }
}
