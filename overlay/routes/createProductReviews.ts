/*
 * Copyright (c) 2014-2026 Bjoern Kimminich & the OWASP Juice Shop contributors.
 * SPDX-License-Identifier: MIT
 */

import { type Request, type Response } from 'express'
import { reviewsCollection } from '../data/mongodb'
import * as security from '../lib/insecurity'

export function createProductReviews () {
  return async (req: Request, res: Response) => {
    const actor = security.authenticatedUsers.from(req)?.data
    if (!actor?.email) return res.status(401).end()
    const message = req.body?.message
    if (typeof message !== 'string' || !message.trim() || message.length > 500) return res.status(400).end()
    await reviewsCollection.insert({
      product: req.params.id, message, author: actor.email, authorId: actor.id, likesCount: 0, likedBy: []
    })
    return res.status(201).json({ status: 'success' })
  }
}
