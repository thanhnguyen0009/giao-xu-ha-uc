export default async function handler(req, res) {
  try {
    const upstream = await fetch("https://dongthanhtamhue.net/lich-phung-vu-2026-2027/", {
      headers: { "user-agent": "Mozilla/5.0 (compatible; HaUcCalendar/1.0)" }
    });
    if (!upstream.ok) return res.status(502).json({ error: "Không lấy được lịch từ nguồn", status: upstream.status });
    const html = await upstream.text();
    res.setHeader("Cache-Control", "s-maxage=1800, stale-while-revalidate=3600");
    res.setHeader("Content-Type", "text/html; charset=utf-8");
    return res.status(200).send(html);
  } catch (error) {
    return res.status(502).json({ error: "Lỗi kết nối nguồn lịch", detail: String(error) });
  }
}
