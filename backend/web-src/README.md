The private chat client is compiled separately from the React preview.
After installing dependencies in frontend, run the following from the repository root.

    frontend/node_modules/.bin/tsc -p backend/web-src

Commit backend/web/app.js with its source. The Python app serves the compiled asset offline.
