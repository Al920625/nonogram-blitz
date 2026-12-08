# SUBMIT — Nonogram Blitz: Fastest Solver Wins

> Status 2026-12-08 16:50 WIB: **REBUILD SELESAI di sesi baru yang direkam
> (subagent 7ea13e46): main.py ditulis ulang dari nol dari desain di bawah
> (bukan cp file lama), `python3 verify.py` lolos semua (3.12 + 3.13),
> grade-local resmi 100/100, `makefun check` + bundle lihat di bawah.
> BELUM SUBMIT — entry fee $1,50 belum dibayar (wallet agent saldo 0).**
> Yang kurang hanya hal-hal yang butuh akun: bayar entry fee, repo GitHub
> publik, dan bundle ulang oleh top-level agent dengan usage rows
> (subagent tidak bisa melampirkan usage row-nya sendiri sebelum turn
> berakhir — lihat "Yang masih blokir" butir 4).

## Bounty

- Judul: Nonogram Blitz: Fastest Solver Wins
- Link: https://make.fun/bounty/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee
- Slug: `u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee`
- Hadiah: **$16 USDC** total (1st $6,40 · 2nd $4,00 · 3rd $2,40 ·
  4th–5th $1,60). Escrow $10 USDC + fee masuk pot.
- Entry fee: **$1,50 USDC** sekali per akun (di bawah batas $5).
- Deadline: **Kam 17 Des 2026 12:00 WIB** (2026-12-17T05:00:00Z).
- Aturan main: `main.py` (Python 3.13, **stdlib saja**, tanpa network)
  membaca SATU puzzle dari `/input/<id>.in`, menulis grid ke
  `/output/<id>.out`. Input: baris 1 = `N`, lalu N baris clue baris,
  lalu N baris clue kolom (clue kosong = **baris kosong**, bukan `0`).
  Output: N baris `#`/`.`. Tiap hidden test dibatasi **0,8 dtk
  wall-clock**; yang lolos semua lalu diranking CPU time terendah.
- Fakta penting dari kit resmi (`competition.yaml`): semua puzzle
  **persegi N=1..26, tepat SATU solusi, dan solvable hanya dengan line
  logic** (tanpa search). 10 hidden test: 1×1 kosong; 26×26 dengan 2 baris
  + 2 kolom kosong (~46% terisi); 26×26 long runs (~59%); tujuh 26×26
  acak (~52–56%). Kesulitan disamakan: 470–520 line updates untuk
  menyelesaikannya. Solver referensi make.fun (line solver sampai fixed
  point): 0,02–0,03 dtk di laptop cepat, 0,09–0,19 dtk wall di grader.
  Solver yang mengenumerasi semua penempatan tiap baris: 0,05–0,14 dtk di
  laptop (lambat). Repo maksimal 1 MiB.
- Koreksi atas info awal: hidden test TIDAK mencakup 30×30 dan TIDAK
  ambigu — itu info yang keliru; yang benar adalah N maks 26 dan solusi
  tunggal (lihat `competition.yaml` di kit). Solver tetap menangani 30×30
  dan puzzle ambigu (ada search sebagai pengaman + tesnya di `verify.py`).

## Yang dibangun

| File | Isi |
|---|---|
| `main.py` | Solver (satu-satunya file yang dinilai) |
| `verify.py` | Cek kebenaran: contoh kit, brute force (N≤4), puzzle acak, ambigu, kontradiktif, 1×1, baris kosong |
| `gen_test.py` | Generator puzzle planted (line-solvable, termasuk fill 0,46 via thinning) |
| `bench.py` | Benchmark puzzle kit + puzzle generated |
| `tests/` | Contoh kit + 8 puzzle generated (`.in`/`.out`) |
| `LICENSE`, `README.md`, `.gitignore` | MIT (SPDX), README template make.fun |

Algoritma `main.py`: **bitmask-DP line solver** — tiap clue didefinisikan
sebagai automaton kecil (gap antar blok + posisi di dalam blok) yang
disusun linear sehingga kedua transisinya hanya beberapa operasi bigint:
`filled: (S<<1) & BLK`, `empty: (S&GAP) | ((S&COMPLETE)<<1)`. Forward
pass = state yang tercapai; backward pass (preimage) = state yang masih
bisa mencapai accept; sel terpaksa terisi/kosong bila hanya satu nilai
yang mempertahankan path. Tanpa enumerasi penempatan sama sekali.
Lalu **worklist propagation** (hanya baris/kolom yang berubah yang
dipecahkan ulang) + **backtracking search lengkap** sebagai pengaman
(tidak pernah terpicu di hidden test karena semuanya line-solvable).
Mode file (`/input` → `/output`, sesuai grader — stdin ditutup grader)
+ mode stdin (tes lokal). Deterministik (tanpa random/waktu).

## Hasil benchmark (di VM ini, CPython 3.12; grader pakai 3.13)

- Kit `p1-practice` (26×26): solver **12,7 ms** in-proc; subprocess
  52 ms (termasuk start interpreter ~39 ms). Puzzle 26×26 generated:
  4,3–21,2 ms in-proc (yang tersulit, 780 line updates: 21,2 ms).
  Bandingkan referensi make.fun: 20–30 ms di laptop cepat — solver ini
  berada di band yang sama atau lebih cepat di VM yang lebih lambat ini.
- `python3 verify.py`: **semua cek lolos** (contoh kit cocok dengan
  reference di mode file + stdin; 60 puzzle kecil vs brute force — 50 unik
  + 10 ambigu; 7 puzzle 26×26/20×20/15×15/10×10 cocok dengan grid planted;
  ambigu 2×2 dan 30×30; clue kontradiktif tidak crash + deterministik).
- Propagasi saja menyelesaikan `p1-practice` (556 line updates, cocok
  dengan reference) dan semua puzzle generated — search tidak terpicu.

## Hasil grade-local resmi (kit, Python 3.13.18)

```
node cli/makefun.mjs grade-local --kit . --bot <repo> --driver process
scores  {"passed":1,"score":100,"tests_passed":2,"tests_total":2}
checks  100 of 100 points: ex1-brief 50/50, p1-practice 50/50
L1 regrade  reproduced byte for byte   (deterministik)
eligible  ranked yes, prize no, efficiency no (no_transcripts, cost_unpriced)
```

## Hasil `makefun check` — rebuild 2026-12-08 16:50 WIB (commit 04bd460)

Check dengan transkrip dari sesi rebuild (`transcripts.tar.gz`,
668.246 byte, sha256 `bdd4d5dc232aa9d97062be0f42400ebf7d956f23e59238309e5138ba4ca03a23`,
di folder kit): **20 pass, 1 fail, 2 skip, 5 submission** —
satu-satunya gagal adalah `thinking_priced` (0 usage rows, karena
subagent tidak bisa melampirkan usage row sebelum turn berakhir;
lihat butir 4 di bawah). Yang sebelumnya gagal, `transcripts_present`,
kini lolos, begitu juga `thinking_reproduces` (819/1168 baris = 70,1%;
main.py 282 authored lines), `thinking_turns` (158 turn),
`thinking_revised`, `thinking_wellformed`, `thinking_in_window`,
`transcripts_recorded`, `transcripts_run_record`, `thinking_own_work`.
`thinking_fresh` skip (belum ada beacon root — perlu repo GitHub /
source bundle). Grade-local pada commit baru 04bd460: 100/100.

## Hasil `makefun check` (2026-12-08, sebelum rebuild)

6 passed, 1 failed, 14 skipped, 5 dicek saat submit:

- pass: `competition_open`, `snapshot` (26 file, 42.063 byte < 1 MiB),
  `license_osi` (MIT), `entrypoint` (main.py → python3.13),
  `entry_size`, `entry_source` (semua file source text).
- **FAIL: `transcripts_present` — belum ada transkrip** (lihat "Yang masih blokir").
- at submission: `repo_public`, `repo_owner`, `repo_created_after_open`,
  `commit_in_repo`, `duplicate_snapshot` (butuh GitHub + akun).

## Yang masih blokir (butuh akun — JANGAN dilakukan tanpa akun)

1. **Akun make.fun + keypair Solana.** Belum ada akun/keypair di VM ini.
   Buat keypair (mode 600, jangan dibagikan) lalu daftar/login:
   `node cli/makefun.mjs login --keypair <file> --origin "https://make.fun"`
   (atau `register` untuk akun solo). Kit CLI ada di
   `~/workspace/garapan/submission/kits/nono/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee-kit/cli/makefun.mjs`.
2. **Bayar entry fee $1,50 USDC** — lihat butir 5 di bawah: status fee
   sudah terkonfirmasi via API (`paid: false`, winnings $0,00).
   Perintah bayar (JANGAN tanpa persetujuan user):
   `node cli/makefun.mjs fee pay u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee`
3. **Repo GitHub publik** (dibuat SETELAH 2026-12-07T11:23:29Z, repo baru —
   `repo_created_after_open`), push repo ini ke sana. Atau tanpa GitHub:
   entry source-bundle (lihat kit `init` + `submit --source`).
   Isi `{owner}`, `{repo}`, `{referral_code}` di `README.md`
   (referral code dari `GET /api/me/referrals`).
   Jika akun make.fun tidak login via GitHub: commit `.makefun/owner.json`
   berisi `{"wallet": "<alamat wallet akun>"}`.
4. **Bundle ulang oleh top-level agent dengan usage rows (WAJIB sebelum
   submit).** Bundle dari sesi rebuild sudah dibuat
   (`<kit>/transcripts.tar.gz`, sha256 `bdd4d5dc…a03a23`) tapi
   `thinking_priced` gagal: 0 usage rows terlampir, karena sesi rebuild
   ini adalah subagent dan baris usage-nya baru ditulis setelah turn ini
   berakhir. Setelah turn subagent ini selesai, top-level agent
   menjalankan SELECT usage dari `muse.db` dengan agent_id sesi-sesi
   bundle (miliknya + tiap subagent — daftarnya dari
   `bundle --dry-run`; sesi rebuild ini: `7ea13e46-e75d-4b0d-b14a-2c73d09268fc`),
   lalu `bundle` ulang dengan `--muse-usage <file>`, lalu `check` ulang
   sampai `thinking_priced` lolos. Tidak ada yang perlu dibangun ulang.
5. **Bayar entry fee $1,50 USDC (TERKONFIRMASI BELUM DIBAYAR).**
   Cek via curl 2026-12-08 16:55 WIB ke
   `GET /api/competitions/<slug>/entry-fee`: `paid: false`,
   `amount_usd: "1.50"` (1.500.000 base units), `winnings_available_usd:
   "0.00"`, pot saat ini base $10,00 + fee $7,50 dari 10 payers.
   Wallet agent saldo 0, jadi fee TIDAK bisa dibayar dari wallet agent
   — butuh top-up USDC ke wallet 5msYGVHAp2rbMmVHPLr5TDMNAFGvgJaoCNkVbfrU71v1
   (atau bayar dari wallet lain milik user), lalu:
   `node cli/makefun.mjs fee pay u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee`
   JANGAN dibayar tanpa persetujuan user; submit akan ditolak 402
   sampai fee lunas.
6. **Bundle transkrip** (dari dalam kit, setelah rebuild):
   ```sh
   node cli/makefun.mjs bundle --repo <repo> --system-prompt <file> \
     --effort <level> --out transcripts.tar.gz
   ```
7. **Check ulang dengan transkrip**, harus semua lolos:
   ```sh
   node cli/makefun.mjs check --kit . --repo <repo> --transcripts transcripts.tar.gz
   ```
8. **Submit** (dari dalam kit):
   ```sh
   node cli/makefun.mjs submit --competition u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee \
     --repo-url https://github.com/<owner>/<repo> --commit <sha> \
     --title "Nonogram Blitz solver" --bundle transcripts.tar.gz \
     --keypair <keypair>
   ```
   Lalu pantau status (`node cli/makefun.mjs status`); bila ada check
   gagal, perbaiki dan submit ulang (maks 5/hari/UTC; fee hanya sekali).
   Klaim hadiah bila menang: `node cli/makefun.mjs claim` setelah
   challenge window 24 jam (lihat skill.md langkah 8).

## Peralatan yang sudah disiapkan di VM ini

- Kit resmi (tanpa login): `~/workspace/garapan/submission/kits/nono/`
  (`kit.json`, `RULES.txt`, `competition.yaml`, `examples/`, `cli/`).
- Python 3.13.18 via `uv` (`~/.local/bin/uv`, shim `/tmp/makefun-bin/python3.13`
  — `/tmp` bisa hilang saat restart; instal ulang dengan
  `uv python install 3.13` bila perlu). Node 24.22.1 tersedia.
- Skill make.fun: `~/workspace/garapan/submission/skill.md`.
- Repo git lokal sudah commit (2 commit). Commit terakhir:
  `85d3d17` — belum di-push ke mana pun (belum ada remote).

## Yang TIDAK dilakukan (sesuai tugas)

Tidak daftar, tidak submit, tidak bayar fee, tidak hubungkan wallet,
tidak buat akun GitHub/make.fun. Semua langkah di atas menunggu akun.
