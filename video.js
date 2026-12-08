// Click-to-play YouTube. The page shows only the thumbnail and a play button;
// YouTube's player (from the privacy-enhanced youtube-nocookie.com, which
// sets no cookies until it plays) loads when someone taps it. Keeps the page
// fast and leaves YouTube out of every visit that doesn't watch.
//
// Markup: <button class="yt-lite" data-yt="VIDEO_ID" data-title="...">
//           <img ...thumbnail...> ... </button>
document.addEventListener("click", (event) => {
  const button = event.target.closest && event.target.closest(".yt-lite[data-yt]");
  if (!button) return;
  const id = button.getAttribute("data-yt");
  const frame = document.createElement("iframe");
  frame.src = `https://www.youtube-nocookie.com/embed/${encodeURIComponent(id)}?autoplay=1&rel=0&playsinline=1`;
  frame.title = button.getAttribute("data-title") || "YouTube video";
  frame.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
  frame.allowFullscreen = true;
  frame.className = "yt-lite__frame";
  const holder = document.createElement("div");
  holder.className = "yt-lite yt-lite--playing";
  holder.appendChild(frame);
  button.replaceWith(holder);
  frame.focus();
});
