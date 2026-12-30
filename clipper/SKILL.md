---
name: skill-clipper
description: Clip farming for paid clipping campaigns (ClippersFarm etc.) - turn a long video (vlog, podcast, stream, interview; Malay/English mixed) into vertical 9:16 short clips with emotion hooks, word-synced karaoke subtitles, face-tracked reframe and post captions, then study TikTok results with A/B tests. Uses faster-whisper, MMS forced alignment, MediaPipe, ffmpeg, FilmCraft, Google Drive and Windsor.ai. Use for any request to clip, buat klip, clipping, clip farming, campaign brief, hook, caption post, A/B test TikTok, or when the user types /skill-clipper.
---

# skill-clipper: kit clip farming campaign

Jawab pengguna dalam **Bahasa Melayu** (santai, "kau/aku"). `$KIT` = folder yang ada SKILL.md ni
(cloud: `/home/user/skill-animasi-3d/clipper`; Windows: `%USERPROFILE%\.claude\skills\skill-clipper`, junction ke `clipper\`).
Repo: `github.com/aimnjmlddn/skill-animasi-3d` (private). Lepas baiki kit, commit dan push.
Docs penuh arahan: `$KIT/README.md`. Dapatan A/B test terkumpul: `$KIT/LEARNINGS.md` (baca dulu sebelum pilih hook).

## Pasang (sekali setiap mesin)
- Linux / cloud: `bash $KIT/setup-clipper.sh` (pip, libegl1, filmcraft-cli dari source ~12 min).
- Windows: `powershell -ExecutionPolicy Bypass -File $KIT\setup-clipper-windows.ps1`.
- Cloud: Whisper dan model alignment dimuat turun dari Hugging Face. Kalau proxy tolak, minta host ni
  dibenarkan (update_environment): `huggingface.co`, `cdn-lfs.hf.co`, `cas-bridge.xethub.hf.co`,
  `us.aws.cdn.hf.co`, `cas-server.xethub.hf.co`; untuk Drive besar: `drive.google.com`, `drive.usercontent.google.com`.
- Model alignment 1.2 GB disimpan di `~/.cache/clipper/mms_fa.onnx` (automatik kali pertama).

## Aliran kerja (ikut susunan)

### 1. Baca brief dulu
Senaraikan dari brief: kadar bayaran dan **baki bajet**, platform yang dikira, **hashtag/tag wajib**
(klip tanpa = ditolak automatik), **perlu credit akaun asal atau tidak**, panjang klip, gaya hook yang dicontohkan, DO / DON'T. Simpan ringkasan dalam
`work/<projek>/BRIEF.md`. Kalau baki bajet kecil, cepat: post lebih awal lebih penting daripada sempurna.

**Cara buat keputusan (pengguna, 30 Dis 2026):** soalan macam "produk nampak di latar, boleh ke?" jawab sendiri
dari brief: kalau brief tak larang, teruskan; kalau brief larang, betulkan (crop/potong). Jangan tanya pengguna.

### 2. Dapatkan video sumber
- Google Drive: folder `Claude Clipper` = sumber, subfolder `Done Video` = hasil.
  Connector Drive hanya muat turun ≤10 MB. Fail besar: minta pengguna set "Anyone with the link", kemudian
  `curl -L -o work/<projek>/source.mp4 "https://drive.usercontent.google.com/download?id=<ID>&export=download&confirm=t"`.
- Link awam: `python $KIT/clip.py fetch URL -o work/<projek>/`.

### 3. Transkrip
`python $KIT/clip.py transcribe work/<projek>/source.mp4` (lalai `large-v3-turbo`, bahasa auto).
- **Jangan** paksa `--lang ms` untuk video campur BM/English: Whisper terjemah ayat English ke BM.
- **Jangan** guna `--prompt` / initial_prompt: buat Whisper berhalusinasi.
- `medium` jadikan BM santai terlalu formal. Kekal `large-v3-turbo`.
- Baca `source.txt`, betulkan nama brand / istilah yang salah dengar terus dalam `source.json`
  (contoh sebenar: "open"→OPAI, "Masih badang"→nasi padang, "Rast Bank"→wristband, "galeria"→calories).
  Tandakan pada pengguna mana-mana pembetulan yang aku **teka**.
- Nama brand: sahkan dari frame video (beg, booth, logo) dengan crop ffmpeg; contoh "Avua/Avwa" = **AVWA** dari beg.
  Nama yang tak dapat disahkan: buang dari klip dengan `skip`, jangan teka di caption.
- Untuk julat klip terpilih: `python $KIT/clip.py retranscribe source.mp4 clips.csv` (multibahasa, ±1 s padding,
  ganti segmen dalam source.json). Lepas tu semak semula ejaan.

**Filem / trailer dengan sari kata tercetak (contoh campaign HAK):** Whisper lemah untuk audio filem (muzik, loghat:
"Puan ialah duit" sepatutnya "Duit tetap duit"). Guna sari kata BM yang tercetak sebagai skrip:
1. Cari jalur sari kata (crop frame penuh), cth. y 718–858 dalam 2048x858.
2. `ffmpeg -vf "fps=3,crop=...,format=gray,lut=y='if(gt(val,190),0,255)'"` → PNG; langkau frame kosong (kiraan piksel gelap);
   `OMP_THREAD_LIMIT=1 xargs -P 4 tesseract {} {} --psm 6 -l eng` (tanpa had thread: 10x lebih lambat).
3. Kumpul frame serupa jadi cue (difflib >0.6); baris bawah = BM. Semak crop untuk cue yang pelik, buang sampah OCR.
4. Tulis `<video>.json` (segmen = cue, masa perkataan diagih ikut panjang huruf) dan render dengan `--no-align`.
5. Potong jalur sari kata asal dari video (`crop=W:716:0:0` → `src.mp4`) supaya tak bertindih dengan sari kata besar kita.
- Elak frame logo yang brief larang (kad tajuk / end card), semak grid frame setiap 2 s.

### 4. Pilih momen dan tulis hook
Satu klip = satu emosi, semua berbeza (brief larang klip berulang). Set lalai 5 emosi:
**1 big title / kontroversi, 2 kata semangat, 3 lawak, 4 happy, 5 sedih**. Kalau tiada momen sedih sebenar,
guna "sentimental" dan beritahu pengguna, jangan reka.

Hook atas skrin (huruf besar, tanpa emoji kerana font Anton tak lukis emoji), ikut gaya contoh brief:
- "RAMAI TAK TAHU KENAPA ...", "KORANG PERNAH ...?", "RAMAI AKAN DISAGREE: ...", "INI ANTARA POINT PALING MENARIK ..."
- Hook mesti benar dan relevan dengan klip (larangan: tajuk mengelirukan, tiada konteks).

Campaign **debat / ragebait** (cth. "OPAI langgar FFM ranking"): semua klip satu emosi (kontroversi);
A/B test cara tanya dalam hook (soalan terus, cabar penonton, minta undi). Metrik utama = komen per 1k views.
Pilih momen di mana penutur sendiri buat kenyataan tegas (bukan kita reka); elak serangan peribadi pada nama orang.
Kalau pengguna bagi video **reference**, ia contoh gaya sahaja (hook, tempo, handle kredit), bukan bahan klip.

Panjang 35–60 s. Pengguna lebih suka **lebih konteks** walaupun klip panjang sikit, asal orang nak tengok.
Mula klip tepat pada ayat kuat (tiada intro panjang); buang bahagian bergumam/meleret dengan lajur `skip`.

`clips.csv`:
```csv
start,end,hook,name,gap,skip
620.2,676.8,RAMAI AKAN DISAGREE: PERFUME INDONESIA 5 TAHUN KE DEPAN,01-big-title,,660.5-663.3
894.4,1016.15,KORANG PERNAH NAMPAK EVENT BRAND LOKAL SERAMAI NI?,04-happy,1.5,898.1-948.45
```
`gap` = saat jeda disimpan (lalai buang jeda >0.5 s; naikkan untuk momen yang perlukan nafas, cth. sorakan).
`skip` = julat masa sumber dibuang, `a-b;c-d`.

### 5. Render
`python $KIT/clip.py batch work/<projek>/source.mp4 clips.csv -o work/<projek>/clips/`
Lalai yang pengguna dah luluskan: 1080x1920, `--fit 4:5` (frame lebih luas + latar kabur, tak terlalu zoom),
punch-in zoom 1.06 pada potongan, reframe ikut muka, caption karaoke Anton 3 perkataan/baris dengan sorotan kuning,
hook kotak putih teks hitam di atas, -14 LUFS. `--fit 9:16` = penuh/zoom (pengguna rasa terlalu zoom).
- `--hook-secs 0` = hook kekal sepanjang klip (gaya reference viral; guna untuk campaign debat).
- `--credit "FULL VLOG: YOUTUBE @NAMA"` = kredit akaun asal kekal di bawah. **Hanya bila brief minta**
  (cth. "make sure the video clearly shows the original account"). Lalai: TIADA credit. Pengguna: "bukan semua perlukan
  credit, depends pada campaign". Semak brief setiap kali; kalau tak jelas, tanya pengguna.
- Dua orang bercakap / kamera ikut orang lain: `--fit 1:1` supaya kedua-dua masuk frame.
- **Podcast lalai pengguna (30 Dis 2026): split tetap, host atas, tetamu bawah, tiada tukar shot.**
  `--podcast "AX,AY;BX,BY" --split-fixed --panel-h-b 0.6 --words-per-line 2 --no-zoom` (A = tetamu, B = host).
  Pengguna: "stay macam tu je pun okay instead of tukar tukar". Gaya tukar shot di bawah hanya bila diminta.
- **Layout podcast tukar shot (reference pengguna, Dis 2026: klip "Sembang Ohh Yeahh")**: close-up penuh 9:16 pada penutur
  utama, split atas-bawah (atas = yang bercakap, bawah = yang mendengar) bila pihak lain bercakap, monolog panjang
  diselang close-up 5 s / split 3 s, sari kata 2 perkataan di sambungan tengah (y=960) atau y=1200 pada close-up.
  `--podcast "AX,AY;BX,BY"` (pusat muka A = penutur utama, B = host/kumpulan host, piksel sumber; ambil dari frame
  dengan `drawgrid`) `--panel-h-b 0.6 --words-per-line 2 --no-zoom`. Siapa bercakap: **guna `--speaker-ref "A:362-379,403-427;B:726.7-745"`**
  (julat sumber yang pasti A / B bercakap, ambil dari transkrip, 3–4 julat setiap pihak, jumlah 30 s+): model suara
  MFCC + GMM, tepat walaupun penutur tiru suara watak. Tanpa ref guna pic suara (pYIN): tersalah bila penutur
  bercerita dengan suara watak (cuba pada Dr Ingky: separuh c04 terbalik). Sampukan pendek B (<0.7 s, "okay") tak tukar shot.
  Hook: render bahagian tanpa hook, kemudian bakar hook 3.5 s pertama masa cantum (`work/ingky/render_pod.sh`),
  sebab hook atas kotak menutup muka dalam split.
- **Podcast satu wide shot, ramai orang** (cth. Dr Ingky, Chic Code): face tracking boleh lompat ke host.
  Guna `--focus-x 0.88` (pusat-x tetap orang utama, 0..1; lajur CSV `focus`) dengan `--fit 4:5 --no-zoom`;
  pilih x supaya produk/jenama di meja tak masuk frame kalau brief larang fokus produk. `gap` 0.6 = jeda dibuang
  tapi masih ada nafas (brief minta buang senyap, pengguna mahu nampak natural).
- **Hook emas tipografi (lalai pengguna, 30 Dis 2026)**: tanpa kotak, `clip.hook_png("ayat pembuka | PERKATAAN UTAMA | penutup", out)`:
  Playfair Display Bold Italic untuk ayat pembuka, Abril Fatface untuk perkataan utama (maks 110 px, pembuka 50 px, lebar teks <=700 px supaya x 180–900: zon selamat), gradient emas berkilat
  + outline gelap + glow. Render bahagian tanpa hook, kemudian overlay PNG pada y=240, 3.5 s, fade
  (`work/ingky/finalize_gold.sh`, hook dalam `hooks_gold.csv`). Pengguna tolak Anton biasa ("bukan typography").
- `--outro "TEKS\nBARIS 2"` (atau lajur CSV `outro`) = CTA di tengah skrin 2 s terakhir (`--outro-secs`).
- **Cold open** (data kita: klip yang buka lembap hilang 65–80% dalam 5 s): render dialog paling panas 2–4 s
  sebagai baris `_a`, babak penuh sebagai `_b` (hook sama, outro hanya pada `_b`), cantum dengan ffmpeg concat.
  Contoh `work/hak/render.sh`.
- Video **review / talking head** (satu orang duduk bercakap, cth. review perfume): pengguna mahu **tanpa jump cut
  dan tanpa zoom** (`--no-tighten --no-zoom`, satu julat berterusan, tiada `skip`) kerana potongan nampak tak natural;
  klip lebih panjang (75–85 s) ok. Perkataan yang Whisper tak jelas: buang dari `source.json` (sari kata kosong),
  jangan potong video.

### 6. Semak sebelum hantar (wajib)
- **Sync**: forced alignment automatik. Semak dengan align semula teks pada audio klip akhir dan banding
  dengan masa caption: sasaran median <40 ms, hampir tiada >200 ms. Pengguna sangat peka "audio dengan skrip tak tally".
- **Visual**: ambil grid frame (ffmpeg `fps=1/5,tile`), pastikan muka di tengah, hook tak potong, caption tak tutup muka.
- Caption: tiada perkataan terbelah ("-BRAND"), ejaan brand betul.
- **Zon selamat UI TikTok** (pengguna hantar screenshot: hook berlanggar tab "Following/For You", CTA bawah
  tertutup dengan caption post). Kedudukan dalam `clip.py` (pemalar `HOOK_Y`, `VIDEO_SHIFT`, `CAP_Y`, `CREDIT_Y`):
  hook mula y=300 (bukan 150), video tengah turun 110 px, sari kata y=1420, CTA bawah pada y=1590.
  Jangan letak teks di atas y≈260, di bawah y≈1610, atau di kanan x>900 (butang like/komen).

### 7. Hantar
- Upload Drive connector hanya ≤~7 MB: klip penuh dihantar dengan SendUserFile; fail teks/caption ke `Done Video`.
- Tulis `CAPTION-POST.md`: untuk setiap klip, hook atas skrin + caption post (soalan untuk komen, emoji ok)
  + **hashtag wajib dahulu**, kemudian hashtag lain brief. Cadangkan susunan post (paling kuat dulu).

## Post dan A/B test (TikTok melalui Windsor.ai)
- **Jangan post atau balas komen tanpa "ya" jelas pengguna untuk setiap tindakan.**
- Windsor `tiktok_organic.create_video_post` hanya terima `video_url` dari domain yang disahkan untuk app Windsor;
  link Drive/Dropbox/Canva ditolak, Windsor tak simpan media. Jadi pengguna post sendiri dari telefon.
  Threads melalui Windsor: teks/gambar sahaja, tiada video.
- Waktu post (data follower @aimnjmlddn, Dis 2026; `audience_activity_hour` dalam UTC, tambah 8 untuk MYT):
  puncak **7–10 malam**, 12 tengah hari–6 petang hampir sama (~10% kurang), elak 2–7 pagi.
  Semak semula dengan `get_data` (`audience_activity_hour`, `audience_activity_count`, last_7d) setiap campaign.
- Ujian: post semua klip dalam satu tetingkap masa, jarak 45–60 min, jangan padam/repost dalam 48 jam.
- Tarik data pada 24 j dan 48 j (`get_data` tiktok_organic, trial Windsor = 30 hari ke belakang sahaja):
  `video_id, video_caption, video_duration, video_views_count, video_average_time_watched, video_full_watched_rate,
  video_likes, video_comments, video_shares, video_favorites, video_new_followers`,
  retention: `video_view_retention_second` + `video_view_retention_percentage` (hold saat ke-3 = kekuatan hook),
  sumber: `video_impression_sources_impression_source` + `_percentage`.
- Banding guna nisbah (masa tonton ÷ panjang, hold 3 s), bukan saat mentah. Tulis dapatan ke `$KIT/LEARNINGS.md`
  (tarikh, campaign, emosi, hook, panjang, metrik, kesimpulan), commit dan push.

## Perangkap yang dah jumpa
- Masa Whisper boleh lari ~2 s di sekitar jeda: sebab tu alignment MMS (`align.py`) dijalankan per chunk ucapan.
- Muzik panjang tanpa suara rosakkan alignment kalau satu blok: chunk ikut jeda ≥1 s (dah dalam kod).
- Fail besar >10 MB tak boleh dibaca connector Drive; jangan cuba berulang, guna curl.
- Ekspresi crop ffmpeg bersarang dalam gagal: guna jumlah linear dengan `clip()` (dah dalam kod).
- ffmpeg pada Windows: path subtitle dengan `C:` rosak; kod jalankan ffmpeg dalam folder temp dengan path relatif.
