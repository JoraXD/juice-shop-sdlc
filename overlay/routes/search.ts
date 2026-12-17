/*
 * Copyright (c) 2014-2026 Bjoern Kimminich & the OWASP Juice Shop contributors.
 * SPDX-License-Identifier: MIT
 */

import { type Request, type Response, type NextFunction } from 'express'

import * as utils from '../lib/utils'
import * as models from '../models/index'

export function searchProducts () {
  return async (req: Request, res: Response, next: NextFunction) => {
    try {
      const q = req.query.q
      if (q !== undefined && typeof q !== 'string') {
        res.status(400).json({ error: 'Invalid search text' })
        return
      }
      const term = q && q !== 'undefined' ? q.slice(0, 200) : ''
      const [products] = await models.sequelize.query(
        'SELECT * FROM Products WHERE (name LIKE $term OR description LIKE $term) AND deletedAt IS NULL ORDER BY name',
        { bind: { term: '%' + term + '%' } }
      )
      for (const product of products as Array<{ name: string, description: string }>) {
        product.name = req.__(product.name)
        product.description = req.__(product.description)
      }
      res.json(utils.queryResultToJson(products))
    } catch (error) {
      next(error)
    }
  }
}
