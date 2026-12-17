/*
 * Copyright (c) 2014-2026 Bjoern Kimminich & the OWASP Juice Shop contributors.
 * SPDX-License-Identifier: MIT
 */

import { type Request, type Response, type NextFunction } from 'express'
import * as security from '../lib/insecurity'
import * as db from '../data/mongodb'
import * as utils from '../lib/utils'

export function showProductReviews () {
  return async (req: Request, res: Response, next: NextFunction) => {
    try {
      const id = String(req.params.id)
      if (!/^[1-9]\d*$/.test(id)) return res.status(400).end()
      const user = security.authenticatedUsers.from(req)
      const rows = await db.reviewsCollection.find({ product: { $in: [id, Number(id)] } })
      const reviews = rows.map((row: any) => ({
        _id: row._id, product: row.product, author: row.author, message: row.message,
        likesCount: row.likesCount, liked: !user || row.likedBy?.includes(user.data.email) === true
      }))
      return res.json(utils.queryResultToJson(reviews))
    } catch (error) {
      next(error)
    }
  }
}
