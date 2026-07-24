-- Deterministic seed dump for Support Ticket Management System
-- Safe to re-run: uses ON CONFLICT upserts on primary keys.
-- Prerequisites: migrate schema to head (users, tickets, comments + enums).

BEGIN;

INSERT INTO users (id, name, email, role)
VALUES
  ('11111111-1111-1111-1111-111111111111', 'Alice Admin', 'alice.admin@example.com', 'ADMIN'),
  ('22222222-2222-2222-2222-222222222222', 'Bob Support', 'bob.support@example.com', 'AGENT'),
  ('33333333-3333-3333-3333-333333333333', 'Charlie User', 'charlie.user@example.com', 'USER'),
  ('44444444-4444-4444-4444-444444444444', 'Dana Agent', 'dana.agent@example.com', 'AGENT')
ON CONFLICT (id) DO UPDATE
SET
  name = EXCLUDED.name,
  email = EXCLUDED.email,
  role = EXCLUDED.role;

INSERT INTO tickets (
  id,
  title,
  description,
  priority,
  status,
  assigned_to_id,
  created_by_id
)
VALUES
  (
    'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
    'Cannot reset password',
    'SSO users receive HTTP 500 when requesting a password reset link.',
    'HIGH',
    'OPEN',
    '22222222-2222-2222-2222-222222222222',
    '33333333-3333-3333-3333-333333333333'
  ),
  (
    'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb',
    'Dashboard widgets blank on Safari',
    'Ticket metrics widgets render empty on Safari 17; Chrome is fine.',
    'MEDIUM',
    'IN_PROGRESS',
    '44444444-4444-4444-4444-444444444444',
    '33333333-3333-3333-3333-333333333333'
  ),
  (
    'cccccccc-cccc-cccc-cccc-cccccccccccc',
    'Export CSV truncates long descriptions',
    'CSV export cuts descriptions longer than 255 characters.',
    'URGENT',
    'RESOLVED',
    '22222222-2222-2222-2222-222222222222',
    '11111111-1111-1111-1111-111111111111'
  )
ON CONFLICT (id) DO UPDATE
SET
  title = EXCLUDED.title,
  description = EXCLUDED.description,
  priority = EXCLUDED.priority,
  status = EXCLUDED.status,
  assigned_to_id = EXCLUDED.assigned_to_id,
  created_by_id = EXCLUDED.created_by_id,
  updated_at = NOW();

INSERT INTO comments (id, ticket_id, message, created_by_id)
VALUES
  (
    'dddddddd-dddd-dddd-dddd-dddddddddddd',
    'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
    'Reproduced on staging with an SSO test account.',
    '22222222-2222-2222-2222-222222222222'
  ),
  (
    'eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee',
    'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb',
    'Investigating WebKit CSS grid issue; patch in progress.',
    '44444444-4444-4444-4444-444444444444'
  ),
  (
    'ffffffff-ffff-ffff-ffff-ffffffffffff',
    'cccccccc-cccc-cccc-cccc-cccccccccccc',
    'Increased CSV field quoting and verified long descriptions.',
    '22222222-2222-2222-2222-222222222222'
  )
ON CONFLICT (id) DO UPDATE
SET
  ticket_id = EXCLUDED.ticket_id,
  message = EXCLUDED.message,
  created_by_id = EXCLUDED.created_by_id;

COMMIT;
