
"use strict";

/* ============================================================
   NOVA AI 2.0 — SERVICE WORKER
   Purpose: PWA app-shell caching
   ============================================================ */

const CACHE_NAME = "nova-ai-shell-v1";

const APP_SHELL = [
    "/",
    "/service-worker.js"
];

/* Install: cache the application shell */

self.addEventListener("install", (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then((cache) => cache.addAll(APP_SHELL))
            .then(() => self.skipWaiting())
    );
});

/* Activate: remove outdated NOVA caches */

self.addEventListener("activate", (event) => {
    event.waitUntil(
        caches.keys()
            .then((cacheNames) =>
                Promise.all(
                    cacheNames
                        .filter((name) =>
                            name.startsWith("nova-ai-") &&
                            name !== CACHE_NAME
                        )
                        .map((name) => caches.delete(name))
                )
            )
            .then(() => self.clients.claim())
    );
});

/* Fetch: serve cached app shell, but never cache API data */

self.addEventListener("fetch", (event) => {
    const request = event.request;
    const url = new URL(request.url);

    if (request.method !== "GET") return;
    if (url.origin !== self.location.origin) return;
    if (url.pathname.startsWith("/api/")) return;

    if (request.mode === "navigate") {
        event.respondWith(
            fetch(request).catch(async () => {
                return (
                    await caches.match("/") ||
                    Response.error()
                );
            })
        );
    }
});
