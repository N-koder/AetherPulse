import asyncio
import json
import random
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Set

from aho_corasick import AhoCorasick
from bloomfilter import BloomFilter
from minhash_lsh import MinHashLSH
from narrative_cluster import NarrativeEngine
from resilience import CircuitBreaker, LRUCache, TokenBucket
from textrank import TextRankSummarizer


@dataclass
class RawArticle:
    url: str
    headline: str
    body: str
    source: str


# Embedded sleek live dashboard served at http://127.0.0.1:8080/
DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>AetherPulse — Real-Time Intelligence Engine</title>
  <style>
    body { font-family: system-ui, sans-serif; background: #0b0f17; color: #e2e8f0; margin: 0; padding: 24px; }
    h1 { margin: 0 0 6px; color: #38bdf8; }
    .sub { color: #94a3b8; margin-bottom: 20px; font-size: 14px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin-bottom: 22px; }
    .card { background: #131b2b; border: 1px solid #1e293b; border-radius: 10px; padding: 14px; }
    .label { font-size: 12px; color: #94a3b8; text-transform: uppercase; }
    .val { font-size: 24px; font-weight: 700; margin-top: 6px; color: #f8fafc; }
    .panels { display: grid; grid-template-columns: 1.4fr 1fr; gap: 16px; }
    .panel { background: #131b2b; border: 1px solid #1e293b; border-radius: 10px; padding: 16px; }
    .narrative { border-left: 3px solid #38bdf8; padding-left: 12px; margin-bottom: 14px; }
    .badge { display: inline-block; background: #1e293b; color: #38bdf8; padding: 2px 8px; border-radius: 999px; font-size: 12px; margin: 2px 4px 2px 0; }
    .log { font-family: ui-monospace, monospace; font-size: 12px; line-height: 1.5; color: #cbd5e1; max-height: 420px; overflow-y: auto; }
    .CLOSED { color: #4ade80; } .OPEN { color: #f87171; } .HALF_OPEN { color: #facc15; }
  </style>
</head>
<body>
  <h1>AetherPulse Live Radar</h1>
  <div class="sub">Bloom Filter &rarr; MinHash LSH &rarr; Aho-Corasick &rarr; TextRank &rarr; DSU + Min-Heap &rarr; SSE Stream</div>

  <div class="grid">
    <div class="card"><div class="label">Total Seen</div><div class="val" id="total">0</div></div>
    <div class="card"><div class="label">Bloom Drops (Exact)</div><div class="val" id="bloom">0</div></div>
    <div class="card"><div class="label">LSH Drops (Copycat)</div><div class="val" id="lsh">0</div></div>
    <div class="card"><div class="label">Unique Processed</div><div class="val" id="unique">0</div></div>
    <div class="card"><div class="label">Avg Pipeline Latency</div><div class="val" id="lat">0 ms</div></div>
    <div class="card"><div class="label">Circuit Breaker</div><div class="val" id="cb">CLOSED</div></div>
  </div>

  <div class="panels">
    <div class="panel">
      <h3>Top-5 Breaking Narratives (DSU + Min-Heap)</h3>
      <div id="narratives">Waiting for stream...</div>
    </div>
    <div class="panel">
      <h3>Live Pipeline Events</h3>
      <div class="log" id="events"></div>
    </div>
  </div>

  <script>
    const src = new EventSource('/events');
    src.onmessage = (e) => {
      const d = JSON.parse(e.data);
      document.getElementById('total').textContent = d.stats.total_ingested;
      document.getElementById('bloom').textContent = d.stats.bloom_dropped;
      document.getElementById('lsh').textContent = d.stats.lsh_dropped;
      document.getElementById('unique').textContent = d.stats.unique_processed;
      document.getElementById('lat').textContent = d.stats.avg_latency_ms.toFixed(2) + ' ms';

      const cbEl = document.getElementById('cb');
      cbEl.textContent = d.stats.circuit_state;
      cbEl.className = 'val ' + d.stats.circuit_state;

      const narEl = document.getElementById('narratives');
      narEl.innerHTML = d.top_narratives.map((n, i) => `
        <div class="narrative">
          <strong>#${i + 1} (${n.article_count} articles)</strong><br/>
          <div>${n.entities.map(t => `<span class="badge">${t}</span>`).join('')}</div>
          <small style="color:#94a3b8">${n.latest_headline}</small>
        </div>
      `).join('') || 'No clusters yet.';

      const logEl = document.getElementById('events');
      logEl.innerHTML = d.recent_events.map(ev => `<div>${ev}</div>`).join('');
    };
  </script>
</body>
</html>
"""


class AetherPulseEngine:
    """
    Full Real-Time Intelligence Pipeline uniting all 6 modules:
    BloomFilter -> MinHashLSH -> AhoCorasick -> TextRank (+LRU & CircuitBreaker) -> DSU + MinHeap -> SSE.
    """

    def __init__(self):
        # Module 1: Exact URL Bouncer
        self.bloom = BloomFilter(expected_elements=100_000, false_positive_rate=0.001)

        # Module 2: Near-Duplicate Copycat Spotter
        self.lsh = MinHashLSH(num_perm=96, num_bands=32, threshold=0.50, shingle_size=2)

        # Module 3: Multi-Entity X-Ray Scanner
        self.scanner = AhoCorasick()
        tracked_entities = [
            "nvidia", "tsmc", "amd", "openai", "arizona", "blackwell", "cowos",
            "bitcoin", "sec", "blackrock", "etf", "ethereum",
            "apple", "foxconn", "tesla", "spacex", "starship", "nasa", "ai",
        ]
        for ent in tracked_entities:
            self.scanner.add_pattern(ent)
        self.scanner.build()

        # Module 4: Zero-Token Summarizer
        self.summarizer = TextRankSummarizer()

        # Module 5: Narrative Dot Connector & Top-K Leaderboard
        self.narratives = NarrativeEngine()

        # Module 6A: Production Guards
        self.summary_cache = LRUCache(capacity=500)
        self.api_limiter = TokenBucket(capacity=5, refill_rate=4.0)
        self.api_breaker = CircuitBreaker(failure_threshold=3, recovery_timeout=6.0)

        # Module 6B: Bounded Async Queue (Backpressure) + SSE Subscribers
        self.queue: asyncio.Queue[RawArticle] = asyncio.Queue(maxsize=128)
        self.sse_clients: Set[asyncio.StreamWriter] = set()

        # Telemetry
        self.total_ingested = 0
        self.bloom_dropped = 0
        self.lsh_dropped = 0
        self.unique_processed = 0
        self.total_latency_ms = 0.0
        self.recent_events: List[str] = []
        self.simulated_api_outage = False

    def _log_event(self, msg: str) -> None:
        self.recent_events.insert(0, msg)
        if len(self.recent_events) > 20:
            self.recent_events.pop()

    def _external_enrich(self, summary: str) -> str:
        """Simulates an external AI enrichment API that can experience outages."""
        if self.simulated_api_outage:
            raise TimeoutError("Upstream AI API timed out")
        return f"[AI Enriched] {summary}"

    def _local_fallback(self, summary: str) -> str:
        """Graceful degradation when CircuitBreaker trips OPEN."""
        return f"[TextRank Fallback] {summary}"

    async def process_article(self, article: RawArticle) -> None:
        t0 = time.perf_counter()
        self.total_ingested += 1

        # GATE 1: Bloom Filter (O(k) exact URL check in RAM)
        if article.url in self.bloom:
            self.bloom_dropped += 1
            self._log_event(f"[BLOOM DROP] Seen URL skipped ({article.source})")
            return
        self.bloom.add(article.url)

        # GATE 2: MinHash LSH (O(1) near-duplicate check)
        dup = self.lsh.insert(article.url, article.body)
        if dup is not None:
            matched_id, sim = dup
            self.lsh_dropped += 1
            self._log_event(f"[LSH DROP {sim*100:.0f}%] Copycat of {matched_id[:28]}...")
            return

        # STAGE 3: Aho-Corasick Single-Pass Entity Scan
        entities = self.scanner.extract_entities(article.headline + " " + article.body, whole_words=True)

        # STAGE 4: LRU Cache + TextRank + Rate-Limited Circuit Breaker
        cached = self.summary_cache.get(article.url)
        if cached is None:
            core_sentences = self.summarizer.summarize(article.body, top_k=2)
            core_text = " ".join(core_sentences) if core_sentences else article.headline
            await self.api_limiter.acquire(cost=1.0)
            enriched = self.api_breaker.call(self._external_enrich, self._local_fallback, core_text)
            self.summary_cache.put(article.url, enriched)

        # STAGE 5: DSU Narrative Clustering
        self.narratives.ingest_article(entities, article.headline)

        self.unique_processed += 1
        elapsed_ms = (time.perf_counter() - t0) * 1000
        self.total_latency_ms += elapsed_ms
        self._log_event(f"[INGESTED {elapsed_ms:.2f}ms] {sorted(entities)} | {article.headline[:48]}")

    def snapshot_payload(self) -> Dict[str, Any]:
        top = self.narratives.get_top_narratives(k=5)
        formatted_top = []
        for cluster in top:
            # Supports both `entities` and `entites` attribute names
            ents = getattr(cluster, "entities", None) or getattr(cluster, "entites", set())
            formatted_top.append({
                "article_count": cluster.article_count,
                "entities": sorted(ents),
                "latest_headline": cluster.headlines[-1] if cluster.headlines else "",
            })

        avg_lat = self.total_latency_ms / self.unique_processed if self.unique_processed else 0.0
        return {
            "stats": {
                "total_ingested": self.total_ingested,
                "bloom_dropped": self.bloom_dropped,
                "lsh_dropped": self.lsh_dropped,
                "unique_processed": self.unique_processed,
                "avg_latency_ms": avg_lat,
                "circuit_state": self.api_breaker.state.value,
            },
            "top_narratives": formatted_top,
            "recent_events": self.recent_events,
        }

    async def broadcast_sse(self) -> None:
        if not self.sse_clients:
            return
        payload = json.dumps(self.snapshot_payload())
        frame = f"data: {payload}\n\n".encode("utf-8")

        dead_clients = []
        for writer in list(self.sse_clients):
            try:
                writer.write(frame)
                await writer.drain()
            except (ConnectionError, OSError):
                dead_clients.append(writer)

        for writer in dead_clients:
            self.sse_clients.discard(writer)

    async def worker_loop(self, worker_id: int) -> None:
        while True:
            article = await self.queue.get()
            try:
                await self.process_article(article)
                await self.broadcast_sse()
            finally:
                self.queue.task_done()

    async def feed_producer(self) -> None:
        """Simulates a noisy real-world stream: unique news, exact URL repeats, copycats, and an API outage."""
        stories = [
            ("https://reuters.com/tsmc-az-1", "Reuters", "TSMC expands Arizona wafer fab",
             "TSMC announced an emergency expansion of its Arizona wafer fabs today. Local traffic was calm. Semiconductor supply chains depend heavily on Arizona expansion."),
            ("https://techblog.io/nvidia-cowos-2", "TechBlog", "Nvidia & AMD fight for TSMC CoWoS",
             "Nvidia confirmed Blackwell GPUs rely directly on TSMC CoWoS packaging. AMD and Nvidia compete aggressively for TSMC wafer allocations."),
            ("https://yahoo.com/repost-tsmc-1", "YahooCopy", "Breaking: TSMC expands Arizona wafer fab!",
             "Breaking: TSMC announced an emergency expansion of its Arizona wafer fabs today! Local traffic was calm. Semiconductor supply chains depend heavily on Arizona expansion now."),
            ("https://coindesk.com/btc-sec-3", "CoinDesk", "SEC reviews spot Bitcoin ETF filings",
             "The SEC opened public review for spot Bitcoin ETF options. Institutional Bitcoin trading volume climbed sharply after the SEC notice."),
            ("https://bloomberg.com/blackrock-btc-4", "Bloomberg", "BlackRock Bitcoin ETF hits record inflows",
             "BlackRock reported record weekly inflows into its Bitcoin ETF product. Analysts link BlackRock momentum directly to Bitcoin ETF adoption."),
            ("https://theverge.com/openai-nvda-5", "TheVerge", "OpenAI deploys 100k Nvidia Blackwell GPUs",
             "OpenAI confirmed deployment of massive Nvidia Blackwell clusters for next-gen AI training. Demand for Nvidia AI accelerators keeps climbing."),
            ("https://spacenews.com/spacex-nasa-6", "SpaceNews", "NASA picks SpaceX Starship for lunar cargo",
             "NASA selected SpaceX Starship for upcoming lunar supply missions. SpaceX engineers completed another static fire ahead of NASA launch milestones."),
        ]

        tick = 0
        while True:
            tick += 1
            # Simulate an upstream AI API outage between ticks 12 and 20 so you can watch CircuitBreaker trip!
            self.simulated_api_outage = (12 <= tick <= 20)

            base_url, src, headline, body = random.choice(stories)
            # 35% chance to emit a brand-new unique URL variation so new stories keep entering over time
            if tick <= len(stories):
                base_url, src, headline, body = stories[tick - 1]
            elif random.random() < 0.35:
                base_url = f"{base_url}?v={tick}"
                headline = f"{headline} (Update #{tick})"
                body = f"Update {tick}: {body} Analysts track new developments closely."

            await self.queue.put(RawArticle(url=base_url, headline=headline, body=body, source=src))
            await asyncio.sleep(0.8)

    async def handle_http(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            raw_req = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=5.0)
            first_line = raw_req.split(b"\r\n", 1)[0].decode("utf-8", errors="ignore")
            path = first_line.split(" ")[1] if len(first_line.split(" ")) >= 2 else "/"

            if path == "/events":
                headers = (
                    "HTTP/1.1 200 OK\r\n"
                    "Content-Type: text/event-stream\r\n"
                    "Cache-Control: no-cache\r\n"
                    "Connection: keep-alive\r\n\r\n"
                ).encode("utf-8")
                writer.write(headers)
                await writer.drain()
                self.sse_clients.add(writer)
                await self.broadcast_sse()
                # Keep connection open until client disconnects
                while writer in self.sse_clients:
                    await asyncio.sleep(1.0)
            else:
                body = DASHBOARD_HTML.encode("utf-8")
                headers = (
                    "HTTP/1.1 200 OK\r\n"
                    "Content-Type: text/html; charset=utf-8\r\n"
                    f"Content-Length: {len(body)}\r\n"
                    "Connection: close\r\n\r\n"
                ).encode("utf-8")
                writer.write(headers + body)
                await writer.drain()
                writer.close()
        except Exception:
            self.sse_clients.discard(writer)
            try:
                writer.close()
            except Exception:
                pass


async def main() -> None:
    engine = AetherPulseEngine()
    server = await asyncio.start_server(engine.handle_http, "127.0.0.1", 8080)
    print("=====================================================")
    print("  AetherPulse Engine LIVE at: http://127.0.0.1:8080  ")
    print("  Press Ctrl+C to stop cleanly.                      ")
    print("=====================================================")

    workers = [asyncio.create_task(engine.worker_loop(i)) for i in range(3)]
    producer = asyncio.create_task(engine.feed_producer())

    try:
        async with server:
            await server.serve_forever()
    except asyncio.CancelledError:
        pass
    finally:
        producer.cancel()
        for w in workers:
            w.cancel()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[AetherPulse] Shutdown complete.")