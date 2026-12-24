export default async function handler(req, res) {
  const folderId = String(req.query?.folderId || "").trim();
  if (!/^[a-zA-Z0-9_-]{10,}$/.test(folderId)) {
    return res.status(400).json({ error: "folderId không hợp lệ" });
  }
  const apiKey = process.env.GOOGLE_DRIVE_API_KEY;
  if (!apiKey) {
    return res.status(503).json({ error: "Chưa cấu hình GOOGLE_DRIVE_API_KEY trên Vercel" });
  }
  try {
    const params = new URLSearchParams({
      q: "'" + folderId + "' in parents and mimeType contains 'image/' and trashed = false",
      pageSize: "1",
      orderBy: "name",
      fields: "files(id,name,mimeType,thumbnailLink,webViewLink)"
    });
    const upstream = await fetch("https://www.googleapis.com/drive/v3/files?" + params.toString(), {
      headers: { "X-Goog-Api-Key": apiKey }
    });
    const data = await upstream.json();
    if (!upstream.ok) {
      return res.status(502).json({ error: data?.error?.message || "Google Drive API không phản hồi" });
    }
    const file = data.files?.[0];
    res.setHeader("Cache-Control", "s-maxage=1800, stale-while-revalidate=3600");
    if (!file) return res.status(404).json({ error: "Thư mục chưa có ảnh hoặc ảnh chưa được chia sẻ công khai" });
    return res.status(200).json({
      imageUrl: "https://drive.google.com/thumbnail?id=" + encodeURIComponent(file.id) + "&sz=w1200",
      fileName: file.name
    });
  } catch (error) {
    return res.status(502).json({ error: "Lỗi khi lấy ảnh từ Google Drive" });
  }
}
