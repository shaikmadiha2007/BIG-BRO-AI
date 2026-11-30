# OPTIONAL: serve the static frontend alone with nginx (not used by the default compose file;
# the backend container already serves the frontend on :3000).
FROM nginx:alpine
COPY frontend/public /usr/share/nginx/html
COPY frontend/src /usr/share/nginx/html/src
