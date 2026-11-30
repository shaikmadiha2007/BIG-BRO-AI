# API
All endpoints except login/health/strings/scholarships need `Authorization: Bearer <token>`.
- POST /api/auth/login {username,password} -> {token,user}
- GET /api/auth/me, POST /api/auth/logout, PUT /api/auth/language {language}
- GET /api/scholarships?q=&cat=&state= ; GET /api/scholarships/{id}
- GET /api/tracker ; POST /api/tracker {id} ; PUT /api/tracker/{id} {status} ; DELETE /api/tracker/{id}
- POST /api/chat {message,lang} -> {reply,source} ; GET/DELETE /api/chat/history
- GET /api/health
