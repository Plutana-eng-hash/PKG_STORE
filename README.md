# PKG-Store

Black-and-purple PS4 homebrew catalogue and BitTorrent download manager.

PKG-Store is a GPL-3.0 derivative of NULL_store by lastrowcritic. It preserves the upstream catalogue and .torrent retrieval flow, native PS4 torrent engine, download manager, installer and background worker. A build-time branding patch applies the PKG-Store identity, black/purple palette, a redesigned six-column/two-row catalogue with larger cover cards, and a refreshed violet bag insignia used inside the app and on the PS4 home screen.

## Build
GitHub Actions builds on pushes, pull requests and manual dispatch. Open Actions > Build PKG-Store, run the workflow, then download the PKG-Store-PS4 artifact. The workflow checks out a pinned upstream revision, applies tools/brand.py, recolours the in-app logo artwork as well as the PS4 home-screen icon to purple, installs/caches OpenOrbis, builds the PS4 application and packages it. A successful Actions run is required before claiming a package is ready; test on a HEN-enabled console.

## Updates and releases

Every successful GitHub Actions build uploads a `PKG-Store-PS4` artifact containing `PKG-Store-PS4.pkg` and `SHA256SUMS.txt`. Builds do **not** create or modify a GitHub Release by default. To publish an update for the store, open **Actions → Build PKG-Store → Run workflow**, set **Publish this successful build as a GitHub Release** to true, and enter a version tag such as `v1.0.0`. Leave it false for test builds. Only an explicitly approved manual dispatch can publish or replace the package attached to a Release; pushes, tags, pull requests, and ordinary manual builds never publish releases.

The PS4 update feed is the repository's GitHub Releases feed. A published release must include the exact asset name `PKG-Store-PS4.pkg`; the stable asset URL is `https://github.com/Plutana-eng-hash/PKG_STORE/releases/latest/download/PKG-Store-PS4.pkg`. The feed is empty until the first approved release is published. Settings now includes a PKG-Store Updates screen that checks the latest GitHub Release, verifies the exact `PKG-Store-PS4.pkg` asset is attached, and reports whether a newer tag is available. The screen is a release checker only: downloading and installing a replacement package from inside the running PS4 app is not yet implemented, so install an approved release package manually until that handoff is added and tested.

## PS4 worker and installation
The standalone download worker now requests the same HEN/GoldHEN permission elevation as the service daemon before it opens the shared PS4 download queue and torrent sockets. If the permission plugin/API cannot grant access, the worker records the reason in its service log and falls back to ordinary app permissions rather than silently stopping. Downloads remain on the PS4 storage. Installing a completed `.pkg` is handled by the store's native PS4 BGFT installer path; the worker is the background downloader, not a separate PC installer. The console must remain awake and HEN active while the worker is running.

## Torrent performance
The upstream engine already supports tracker and DHT peer discovery. The derivative retains that engine and the same catalogue/torrent retrieval path. It increases peer discovery and request windows, retries peers that keep choking the client sooner, rotates two optimistic upload slots every 15 seconds (instead of one every 30 seconds), and uses a more aggressive but bounded connection scheduler. Every torrent now spends its first 10 seconds actively discovering and connecting to peers before requesting file blocks; the transfer screen reports connected, connecting, and failed peer counts during this preflight and throughout the transfer. Failed counts are cumulative connection/handshake/choke failures, not the number of discovered peers. The scheduler can keep up to 20 outgoing handshakes in flight in PS4 socket-compatibility mode, starts up to 16 new attempts per scheduling pass, and retries failed peers with a 5/10/20-second backoff instead of 15/30/60/120 seconds. This helps replace dead or unreachable candidates faster without treating discovered peers as connected peers. Actual speeds depend on swarm health, seeders, peer reachability, upload availability, storage and PS4 network conditions; no client change can force remote peers to upload or guarantee a target speed. The higher connection/request limits can also increase memory and network use, so test on-console.

## License
GPL-3.0 applies to this derivative. The upstream checkout, including its license and notices, is included in every build. PKG-Store is independent and not affiliated with Sony.


## Download scheduling\n\nThe native torrent manager now allows up to **three simultaneous download jobs** (previously two). This is a bounded concurrency increase, not a promise of higher speed: swarm health, seeders, storage speed, network conditions and available memory still determine real throughput. The existing persistent queue, peer discovery, retries and per-job transfer state remain in place.\n\n## USB / external download storage
Open **Settings → Download location**. The picker lists internal storage and any USB volumes the PS4 has mounted (USB 0–7). Choose a drive, then choose **Use this folder** or browse into a folder. PKG-Store checks that the selected volume is mounted, writable, and can create its downloads directory before saving it. New downloads go to that destination; existing queue entries keep their original paths. Keep the drive connected while downloading or installing packages from it. If a USB drive does not appear, reconnect it and check that the PS4 has mounted it and that it is writable.


## Library
The **Library** tab scans installed PS4 titles and stored PKG files across supported internal and USB paths. It reads title metadata and each installed app's own `icon0.png`, shows title IDs, versions, categories and file entries, and uses a paged artwork grid. **L3** rescans. **Triangle** requests uninstall through the PS4 AppInstUtil service (supported HEN/firmware permissions are required). **Square** exports the original PKG to the selected download drive's `exports/` folder.

**Cross on a stored PKG** opens the verified installer picker when that file belongs to a completed PKG-Store download. The existing package inspection, download-directory validation and PS4 BGFT install flow are retained. **Cross on an installed game** opens Game actions and performance; choose **Find / download this game** to search Discover using that game's title ID, so you can find its available package variants, updates or another region without retyping the title. After downloading, use the Library PKG entry to open the installer picker.

The PS4 normally does not retain the original installable PKG after installation. Library export copies the original package when it is still present in the completed download queue; it does not rebuild or repackage installed game data. A title-specific FPS/VSync preference is only a saved preference and does not itself patch or overclock a game.

The PKG-Store icon artwork is a fixed brand asset; Library and layout updates must not modify it.


## Discovery and saved preferences
The Discover catalogue keeps the existing source filter, title search, favorites/saved collection, release-year collection and sort options. Settings now saves a grid-size preference across launches: Compact (6 columns), Balanced (5 columns), or Large covers (4 columns). Navigation and page jumps follow the selected grid layout. Favorites are stored in the local store data folder and remain available after restarting the app.
