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
  http.get('*/api/v1/tickets/stats', () =>
    HttpResponse.json({
      success: true,
      data: {
        total: 0,
        byStatus: { open: 0, in_progress: 0, resolved: 0, closed: 0, cancelled: 0 },
        byPriority: { low: 0, medium: 0, high: 0, urgent: 0 },
      },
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
