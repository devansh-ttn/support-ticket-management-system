import { http, HttpResponse } from 'msw'
import { setupServer } from 'msw/node'

export const server = setupServer(
  http.get('*/api/v1/tickets', () =>
    HttpResponse.json({
      success: true,
      data: [],
      meta: { page: 1, pageSize: 50, total: 0, totalPages: 0 },
    }),
  ),
  http.get('*/api/v1/tickets/:id/comments', () =>
    HttpResponse.json({
      success: true,
      data: [],
      meta: { page: 1, pageSize: 50, total: 0, totalPages: 0 },
    }),
  ),
  http.get('*/api/v1/health', () => HttpResponse.json({ success: true, data: { status: 'ok' } })),
)
