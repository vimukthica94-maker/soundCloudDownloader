document.addEventListener('DOMContentLoaded', () => {
  const urlInput = document.getElementById('urlInput');
  const fetchBtn = document.getElementById('fetchBtn');
  const fetchSpinner = document.getElementById('fetchSpinner');
  const errorAlert = document.getElementById('errorAlert');
  const errorMessage = document.getElementById('errorMessage');

  const previewCard = document.getElementById('previewCard');
  const artworkImg = document.getElementById('artworkImg');
  const typeBadge = document.getElementById('typeBadge');
  const mediaTitle = document.getElementById('mediaTitle');
  const mediaArtist = document.getElementById('mediaArtist');
  const metaDuration = document.getElementById('metaDuration');
  const metaDurationWrapper = document.getElementById('metaDurationWrapper');
  const metaTrackCount = document.getElementById('metaTrackCount');
  const metaTrackCountWrapper = document.getElementById('metaTrackCountWrapper');
  const metaGenre = document.getElementById('metaGenre');
  const metaGenreWrapper = document.getElementById('metaGenreWrapper');

  const playlistSection = document.getElementById('playlistSection');
  const trackList = document.getElementById('trackList');

  const formatSelect = document.getElementById('formatSelect');
  const qualitySelect = document.getElementById('qualitySelect');
  const downloadBtn = document.getElementById('downloadBtn');

  const progressCard = document.getElementById('progressCard');
  const progressStatus = document.getElementById('progressStatus');
  const progressPercent = document.getElementById('progressPercent');
  const progressBarFill = document.getElementById('progressBarFill');
  const progressFileName = document.getElementById('progressFileName');
  const progressMeta = document.getElementById('progressMeta');

  const completedCard = document.getElementById('completedCard');
  const fileList = document.getElementById('fileList');

  let currentInfo = null;
  let activeJobId = null;
  let pollInterval = null;

  function showError(msg) {
    errorMessage.textContent = msg;
    errorAlert.classList.remove('hidden');
  }

  function hideError() {
    errorAlert.classList.add('hidden');
  }

  // Inspect Link Event Listener
  fetchBtn.addEventListener('click', handleFetchInfo);
  urlInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') handleFetchInfo();
  });

  async function handleFetchInfo() {
    hideError();
    const url = urlInput.value.trim();
    if (!url) {
      showError('Please paste a SoundCloud URL.');
      return;
    }

    fetchBtn.disabled = true;
    fetchSpinner.classList.remove('hidden');
    previewCard.classList.add('hidden');
    progressCard.classList.add('hidden');
    completedCard.classList.add('hidden');

    try {
      const response = await fetch('/api/info', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url })
      });

      const data = await response.json();
      if (!response.ok || !data.success) {
        throw new Error(data.detail || 'Failed to inspect link.');
      }

      currentInfo = data.info;
      renderPreview(currentInfo);
    } catch (err) {
      showError(err.message);
    } finally {
      fetchBtn.disabled = false;
      fetchSpinner.classList.add('hidden');
    }
  }

  function renderPreview(info) {
    typeBadge.textContent = info.type.toUpperCase();
    mediaTitle.textContent = info.title;
    mediaArtist.textContent = info.artist || info.uploader || 'SoundCloud Artist';

    // Artwork
    const placeholderArt = 'https://a-v2.sndcdn.com/assets/images/sc-icons/ios-1024x1024-37583f70.png';
    artworkImg.src = info.thumbnail || placeholderArt;

    if (info.type === 'track') {
      metaDuration.textContent = info.duration_formatted || '00:00';
      metaDurationWrapper.classList.remove('hidden');
      metaTrackCountWrapper.classList.add('hidden');
      playlistSection.classList.add('hidden');

      if (info.genre) {
        metaGenre.textContent = info.genre;
        metaGenreWrapper.classList.remove('hidden');
      } else {
        metaGenreWrapper.classList.add('hidden');
      }
    } else {
      // Playlist
      metaTrackCount.textContent = `${info.track_count} Tracks`;
      metaTrackCountWrapper.classList.remove('hidden');
      metaDurationWrapper.classList.add('hidden');
      metaGenreWrapper.classList.add('hidden');

      // Populate Track List
      trackList.innerHTML = '';
      (info.entries || []).forEach((t, i) => {
        const item = document.createElement('div');
        item.className = 'track-item';
        item.innerHTML = `
          <span class="track-name">${i + 1}. ${escapeHtml(t.title)}</span>
          <span class="track-time">${t.duration_formatted}</span>
        `;
        trackList.appendChild(item);
      });
      playlistSection.classList.remove('hidden');
    }

    previewCard.classList.remove('hidden');
  }

  // Trigger Download Event
  downloadBtn.addEventListener('click', async () => {
    if (!currentInfo) return;

    hideError();
    downloadBtn.disabled = true;
    progressCard.classList.remove('hidden');
    completedCard.classList.add('hidden');

    progressBarFill.style.width = '0%';
    progressPercent.textContent = '0%';
    progressStatus.textContent = 'Initializing download...';

    try {
      const response = await fetch('/api/download', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          url: currentInfo.url,
          format: formatSelect.value,
          quality: qualitySelect.value
        })
      });

      const data = await response.json();
      if (!response.ok || !data.success) {
        throw new Error(data.detail || 'Download request failed.');
      }

      activeJobId = data.job_id;
      startStatusPolling(activeJobId);
    } catch (err) {
      showError(err.message);
      downloadBtn.disabled = false;
      progressCard.classList.add('hidden');
    }
  });

  function startStatusPolling(jobId) {
    if (pollInterval) clearInterval(pollInterval);

    pollInterval = setInterval(async () => {
      try {
        const res = await fetch(`/api/status/${jobId}`);
        if (!res.ok) return;

        const job = await res.json();
        const percent = Math.min(100, Math.max(0, job.percentage || 0));

        progressBarFill.style.width = `${percent}%`;
        progressPercent.textContent = `${percent.toFixed(0)}%`;

        if (job.status === 'downloading') {
          progressStatus.textContent = 'Downloading audio stream...';
          progressFileName.textContent = job.current_file || 'Fetching track data...';
          progressMeta.textContent = job.speed ? `Speed: ${(job.speed / 1024 / 1024).toFixed(2)} MB/s` : 'Downloading...';
        } else if (job.status === 'processing_metadata') {
          progressStatus.textContent = 'Converting audio & Tagging ID3 Metadata...';
          progressMeta.textContent = 'Please wait...';
        } else if (job.status === 'completed') {
          clearInterval(pollInterval);
          progressCard.classList.add('hidden');
          downloadBtn.disabled = false;
          renderCompleted(job.result);
        } else if (job.status === 'failed') {
          clearInterval(pollInterval);
          progressCard.classList.add('hidden');
          downloadBtn.disabled = false;
          showError(`Download failed: ${job.error || 'Unknown error'}`);
        }
      } catch (e) {
        console.error('Polling status error:', e);
      }
    }, 500);
  }

  function renderCompleted(result) {
    if (!result || !result.downloaded_files) return;
    fileList.innerHTML = '';

    result.downloaded_files.forEach(filepath => {
      const filename = filepath.split('/').pop();
      const item = document.createElement('div');
      item.className = 'file-item';
      item.innerHTML = `
        <span class="file-name">♫ ${escapeHtml(filename)}</span>
        <a href="/api/file/${encodeURIComponent(filename)}" download="${escapeHtml(filename)}" class="btn-file-dl">
          Save File 💾
        </a>
      `;
      fileList.appendChild(item);
    });

    completedCard.classList.remove('hidden');
  }

  function escapeHtml(str) {
    return (str || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
});
