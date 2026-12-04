PGH Media Storage Upgrade (Preview)
------------------------------------
Image uploads (max 8 MB per image) now use IndexedDB Blob storage instead of localStorage base64.
Open index.html and admin.html using the SAME origin and browser.
Recommended local test: run `python -m http.server 8000` inside this folder and visit http://localhost:8000/admin.html
On some browsers, file:// access may have different origins or IndexedDB restrictions.
The JSON export backs up text records and media references, NOT the actual IndexedDB image bytes. Keep original photos separately.
Do not clear browser site data or use incognito for permanent storage.
This is NOT a multi-device or production media system; requires backend storage, secure admin authentication and database for production.
No patient data should be uploaded to this prototype.
