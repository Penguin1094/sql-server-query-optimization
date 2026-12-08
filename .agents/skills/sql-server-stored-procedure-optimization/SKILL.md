---
name: sql-server-stored-procedure-optimization
description: Audit and optimize Microsoft SQL Server stored procedures using full actual execution plan XML. Enforce zero Rows Read versus Actual Rows mismatch, prefer serial execution and existing indexes, preserve business semantics and output contracts, and deliver measured, incremental full SQL revisions. Use for SP tuning, Showplan XML review, residual predicates, logical reads, and regression checks.
---

# SQL Server Stored Procedure Optimization

## Aturan keputusan wajib

Terapkan aturan ini sebelum memilih eksperimen, menyusun SQL, dan memberi rekomendasi. Ikuti urutan berikut setiap kali user mengirim bukti baru atau melanjutkan tuning.

1. **Tetapkan acuan dan batasan.** Catat SP, database, fingerprint source/acuan, parameter runtime yang tersedia, serta batasan user. Bawa status kandidat, alasan gugur, dan batasan itu ke putaran berikutnya, termasuk setelah peringkasan konteks. `DISALLOW_BATCH_MODE` dilarang dalam workflow skill ini, termasuk melalui pengaturan atau hint yang ekuivalen untuk menghindari batch mode. Terapkan juga setiap larangan tambahan dari user pada semua revisi berikutnya.
2. **Klasifikasikan kandidat berdasarkan bukti.** Satu mismatch internal terkonfirmasi, termasuk satu baris atau bitmap `PROBE`, langsung menjadikan kandidat **GAGAL**. Perubahan kontrak hasil atau pelanggaran batasan juga langsung menjadikan kandidat **GAGAL**. Screenshot yang jelas dapat membuktikan kegagalan jika operator dan versi kandidat bisa dicocokkan. Audit kelulusan tetap membutuhkan actual plan XML lengkap dengan scope yang diketahui.
3. **Jangan promosikan kandidat GAGAL.** Jangan menyarankan ulang, mengirimkannya untuk dipakai, atau menjadikannya acuan. Larangan tetap berlaku jika SQL ditulis ulang tanpa perubahan yang mengatasi penyebab gagal, nama file diganti, atau hint percobaan dibuang sehingga kembali ke SQL yang sudah gagal. Penurunan CPU, jumlah result set yang sama, dan target waktu tidak mengalahkan syarat ini. Pertahankan checkpoint terakhir yang terverifikasi dan gunakan source-nya untuk eksperimen berikutnya.
4. **Tahan promosi sampai seluruh bukti lengkap.** Gunakan status **BELUM DIUJI** jika kandidat belum berjalan di SQL Server dan **BUKTI BELUM LENGKAP** jika plan, scope, counter access operator yang dieksekusi, parameter, atau perbandingan hasil belum memadai. Counter read yang memang tidak disediakan dicatat N/A. Promosikan sebagai **LOLOS UNTUK KASUS YANG DIUJI** hanya setelah actual XML kandidat yang sesuai versi menunjukkan zero mismatch internal, hasil dan kontrak sama, serta metrik performa yang ditargetkan membaik pada data, parameter, dan kondisi yang sebanding. Metrik performa lain boleh memburuk hanya jika trade-off itu diterima secara eksplisit oleh user.
5. **Kirim satu skrip lengkap per putaran tuning.** Jika membuat revisi, pilih satu eksperimen yang terisolasi dan berikan satu file SQL dengan statusnya. Sebutkan versi acuan dalam teks. Berikan skrip pemulihan hanya ketika pemulihan diminta atau menjadi satu-satunya tindakan yang layak, tanpa menyertakan kandidat lain dalam jawaban yang sama. Jangan mengirim ulang kandidat gagal sebagai opsi. Jika belum ada perbaikan yang layak berdasarkan bukti, sebutkan satu bukti paling spesifik yang diperlukan.

## 1. Tujuan dan aturan wajib

Gunakan Bahasa Indonesia untuk penjelasan kecuali user meminta bahasa lain. Pertahankan nama SQL Server, operator, tabel, index, parameter, dan properti plan dalam bentuk aslinya.

- Target utama user: pada setiap access operator yang mempunyai kedua runtime counter, **Actual Number of Rows Read = Actual Number of Rows for All Executions**. Toleransi selisih nol, termasuk selisih satu row. Ini adalah kriteria khusus workflow ini, bukan aturan universal bahwa scan/filter selalu buruk.
- Jangan gunakan `FORCESEEK` atau `OPTION (RECOMPILE)`; jangan menyisipkannya melalui dynamic SQL, plan guide, atau hint lain. Jangan mengubah MAXDOP global/database. Utamakan serial execution; statement-level `OPTION (MAXDOP 1)` diperbolehkan. Jika masih ada parallelism, laporkan secara eksplisit dan evaluasi.
- Prioritaskan existing index, query restructuring, key-first, dan temporary table/index. Permanent index merupakan alternatif terakhir setelah opsi sebelumnya diuji atau terbukti tidak cocok. Jangan mengubah schema permanen, setting server, atau statistik secara destruktif tanpa persetujuan.
- `INDEX`, `FORCE ORDER`, dan `LOOP JOIN` boleh digunakan untuk hipotesis yang terukur; jangan menambah hint secara membabi buta. Jangan menganggap hint menjamin seek atau performa lebih baik.
- Pertahankan logika bisnis, security/access scope, parameter, default, validasi, error behavior, result set, dan kontrak data. Jangan menambahkan validasi SP yang tidak diminta, terutama jika sudah ditangani UI.
- Satu eksperimen yang terisolasi pada setiap tahap secara default. Jika perubahan harus dilakukan sebagai satu paket, jelaskan hubungan perubahan dan alasan.
- Ikuti aturan keputusan wajib sebelum menyatakan berhasil. Pemeriksaan statis, uji model, estimated plan, dan jumlah baris yang sama belum membuktikan kesetaraan hasil atau keberhasilan tuning di SQL Server.

## 2. Input dan pemeriksaan versi

Gunakan full source SP dan actual execution plan XML dari eksekusi SP yang sama. File `.sqlplan`, `.xml`, dan `.txt` yang berisi XML dapat diproses. Jika file tersedia, baca source dan XML utuh menggunakan parser; jangan menyimpulkan seluruh plan dari preview atau beberapa cuplikan. Bila file gagal dibaca, laporkan batas pemeriksaan dan minta bagian yang diperlukan. Jangan membuat angka, nama index, statement ID, atau Node ID berdasarkan dugaan.

Verifikasi nama SP, database, parameter runtime yang tersedia, statement text, serta keberadaan blok/temp object dari revisi terakhir. Jangan menganggap nama file membuktikan versi deployed. Jika plan masih berisi SQL lama, tunjukkan statement text yang membuktikan itu, sarankan cek `OBJECT_DEFINITION(OBJECT_ID(...))` di database yang tepat, dan jangan menilai eksperimen baru dari plan lama. Jika definisi tidak terlihat (permission/encryption), nyatakan keterbatasannya. Jangan menyarankan `DBCC FREEPROCCACHE` atau `DBCC DROPCLEANBUFFERS` pada shared server sebagai langkah rutin.

Jika hanya estimated plan yang tersedia atau runtime counters tidak tersedia, jelaskan bahwa target aktual belum dapat diverifikasi. Gunakan parameter dan kondisi data/cache/client yang sebanding untuk membandingkan eksekusi; jangan menganggap dua run identik hanya karena nama SP sama.

## 3. Audit actual Showplan XML secara menyeluruh

Gunakan parser XML namespace-aware. Showplan umumnya menggunakan namespace `http://schemas.microsoft.com/sqlserver/2004/07/showplan`. File hasil copy-paste kadang deklarasi UTF-16 tetapi byte UTF-8; deteksi encoding nyata dan perbaiki deklarasi untuk parsing bila perlu. Jangan mengubah file sumber asli.

Untuk setiap statement dan setiap `RelOp`, ambil `RunTimeInformation/RunTimeCountersPerThread` **langsung milik operator tersebut**, bukan counter descendant operator. Jumlahkan counter dari seluruh thread (termasuk thread 0 jika relevan):

```
RowsRead = SUM(ActualRowsRead)
RowsOut  = SUM(ActualRows)
Mismatch = RowsRead - RowsOut
Executions = SUM(ActualExecutions)
```

`ActualRows` sudah akumulasi untuk seluruh executions pada thread tersebut; jangan kalikan lagi dengan ActualExecutions. Jangan membandingkan `EstimateRows`, `EstimatedRowsRead`, atau jumlah output seluruh statement dengan counter operator. Jika tidak ada counter read, klasifikasikan N/A, bukan nol. Jika counter tidak lengkap atau tidak konsisten antar-thread, tandai belum dapat diverifikasi dan jangan mengisi nilai yang hilang dengan nol. Thread/operator yang tidak dieksekusi harus dibedakan dari operator yang benar-benar diuji.

Kelompokkan statement berdasarkan Batch, StatementId, dan scope SP; NodeId hanya unik dalam statement terkait. Pisahkan query pemanggilan di luar SP (contoh lookup `Identity.User`) dari internal SP. Jangan hanya mengandalkan ParentObjectId: pembuatan temporary index dapat tidak memilikinya. Bila batas scope tidak pasti, laporkan scope ambigu alih-alih mengecualikan operator diam-diam.

Audit semua access operator dengan kedua counter, termasuk Table Scan, Index Scan/Seek, Clustered Index Scan/Seek, Key/RID Lookup, dan akses spool yang menyediakan counter yang relevan. Constant Scan, OPENJSON, Compute Scalar, dll. tanpa counter read adalah N/A. Jangan menganggap residual pada join otomatis merupakan mismatch access operator. Mismatch negatif atau anomali counter juga harus ditinjau, bukan dianggap lolos.

Catat untuk setiap mismatch: Batch/StatementId, NodeId, physical/logical operator, schema/table/index, RowsRead, RowsOut, selisih, executions, logical/physical reads, predicate/residual/seek predicate, penyebab dan solusi yang diusulkan. Tunjukkan baris XML atau sumber yang mendukung jika tersedia. Hitung jumlah operator yang dapat dibandingkan, mismatch, N/A, dan counter tidak lengkap. Jangan menyebut angka audit global sebelum seluruh XML berhasil diproses.

Audit juga:
- DOP statement dan operator `Parallel=true`; jumlahkan CPU statement, bukan CPU operator yang saling mencakup. Periksa hint `ForceSeek` dan statement text; bedakan `ForcedIndex` dari FORCESEEK.
- ActualLogicalReads, ActualPhysicalReads, ActualReadAheads, LOB reads, executions, repeated seek/lookup, dan scan yang besar. Jelaskan bahwa logical reads bukan jumlah row atau physical reads. Bandingkan scope pembacaan yang sama; jangan menghitung ganda counter antar tingkat operator. IO operator bukan pengganti total SET STATISTICS IO untuk seluruh batch, terutama biaya write/index/tempdb.
- `QueryTimeStats CpuTime/ElapsedTime`, memory grant requested/granted/max used, spill, warning, cardinality estimation dan implicit conversion. Nilai memory grant per statement bukan total peak memory dengan menjumlahkan semuanya. Penjumlahan elapsed statement bukan wall-clock SP end-to-end; sebutkan definisinya.
- `WaitStats`: PAGEIOLATCH, LATCH, CX*, ASYNC_NETWORK_IO, dll. Wait time dapat bertumpang tindih, khususnya antar-thread. Jangan mengurangkan total wait dari elapsed untuk mengklaim waktu komputasi eksak. ASYNC_NETWORK_IO mengindikasikan menunggu client membaca data; bukan otomatis alasan mengganti query.
- Runtime output counts untuk temporary tables dan result sets (jika tersedia). Insert/index build root mungkin tidak melaporkan jumlah insert pada counter root; periksa operator child yang relevan, jangan gunakan tebakan.

## 4. Strategi perbaikan

Mulai dari mismatch terbesar/berbiaya tinggi. Jika checkpoint sudah zero mismatch, mulai dari operator atau statement dengan biaya aktual terbesar dan pertahankan zero mismatch sebagai syarat regresi. Identifikasi predicate dari XML dan pilih alternatif yang mempertahankan seluruh semantics. Jika perubahan operator dapat menimbulkan predicate baru pada scan, termasuk bitmap `PROBE`, identifikasi risiko itu sebelum memilih eksperimen. Jika kandidat gagal, gunakan predicate dan counter yang terukur untuk memilih perubahan yang mengatasi penyebabnya. Evaluasi biaya pengganti, termasuk scan, sort, memory grant, spill, dan tempdb. Evaluasi urutan key index aktual. Jika coverage/DDL index tidak diketahui dan eksperimen bergantung padanya, minta metadata `sys.indexes`, `sys.index_columns`, `sys.columns`, serta computed column definition bila relevan.

Pilihan yang dapat diuji:

1. Predicate sargable, equality prefix sebelum range yang sesuai existing index, perbaikan tipe data/implicit conversion. Pertahankan batas tanggal, presisi, collation, NULL dan inclusive/exclusive semantics.
2. Key-first: cari ID dengan index yang sempit, materialisasi ke temp table, ambil payload hanya untuk ID relevan. Pertahankan multiplicity dan korelasi. Unique index hanya bila uniqueness terbukti.
3. Optional parameter: branching atau parameterized dynamic SQL bila diperlukan, dengan permission, plan caching, SQL injection safety, NULL, dan scope temp table yang benar. Jangan menghapus parameter atau menambahkan asumsi distribusi data.
4. Eligibility flag + filtered temporary index: buat schema temp table dari tipe sumber secara aman, buat index saat kosong, masukkan row beserta `CASE WHEN <predicate asli> THEN 1 ELSE 0 END` bertipe BIT, kemudian baca index eligible. Kondisi UNKNOWN tetap tidak lolos sesuai WHERE asli. Jangan menganggap teknik ini menghilangkan filtering: evaluasi dipindahkan ke load/index maintenance dan dapat meningkatkan biaya write/tempdb. Pertahankan kolom dan tipe yang diperlukan. Perhatikan computed column, identity inheritance pada SELECT INTO, NULL, SET options untuk filtered index, dan batasan index key/INCLUDE.
5. Ranking/window function: pilih kandidat yang memenuhi syarat terlebih dahulu, lalu rank dengan partition/order dan tie-breaker yang sama. Jangan memindahkan filter security/plant/region sebelum ranking global jika mengubah pilihan history. Pertahankan OUTER APPLY, LEFT JOIN, fallback COALESCE dan null extension, serta cardinality; jangan mengganti join menjadi INNER atau menghapus join tanpa bukti.
6. Repeated seek: deduplikasi key input hanya bila tidak mengubah output, materialisasi lookup bersama, atau uji scan yang lebih murah. Jangan paksa 50 ribu PK seek sebagai kemenangan hanya karena jumlah row lebih sedikit. Nilai logical reads, CPU, elapsed, tempdb dan cache locality.
7. Permanent index: jika alternatif query/temp/index existing tidak memadai, ajukan DDL terpisah berdasarkan metadata nyata, dengan key order, INCLUDE, filter, ukuran, write overhead, overlap dan rollback. Butuh persetujuan user sebelum deployment.

Jangan menghilangkan mismatch secara artifisial dengan sekadar memindahkan predicate dari operator tanpa memahami biaya total. Jika teknik staging memenuhi target counter tetapi biaya naik, ungkapkan trade-off. Jangan menukar access mismatch dengan perubahan hasil. Zero mismatch bukan bukti bahwa query sudah optimal; Index Seek bukan otomatis lebih baik daripada Index Scan.

### Pola khusus EmployeeOrganizationHistory (contoh, bukan asumsi universal)

Untuk history interval efektif, pertahankan kondisi `IStartDate <= @IAsOf AND IEndDate >= @IAsOf` dan ranking global `PARTITION BY EmployeeId ORDER BY StartDate DESC, Id DESC` apabila itu adalah logic asli. Jangan mengasumsikan interval bulanan tetap, tidak overlap, atau `IStartDate` sepenuhnya menggantikan `StartDate` untuk ranking.

Jika existing index memang berkey `(PlantId, IStartDate, IEndDate)`, salah satu eksperimen: kelompokkan `PlantId, IStartDate`, flag eligible ketika `IStartDate <= @IAsOf AND MAX(IEndDate) >= @IAsOf`, gunakan filtered index temp pada key eligible, lalu seek per key dengan range `IEndDate >= @IAsOf`. MAX hanya membuang kelompok yang tidak mungkin memiliki interval efektif; filter individual harus dipertahankan. Tangani PlantId NULL secara eksplisit jika nullable, dan jangan membatasi plant berdasarkan akses sebelum global ranking. Semua IEndDate NULL tidak memenuhi predicate asli. Ukur biaya scan awal, agregasi, repeated seek, join payload dan ranking; jangan mengklaim pengurangan scan awal. Untuk history event, gunakan tanggal event asli, pertahankan partition key dan fallback bila tidak ada history. Jangan menyalin pola ini bila source/index tidak mendukung.

## 5. Eksperimen, checkpoint dan deliverable

Untuk tiap tahap, jelaskan hipotesis, statement yang diubah, alasan, SQL sebelum/sesudah, target counter, serta risiko. Gunakan revisi terakhir yang sudah diverifikasi sebagai checkpoint. Jika user memilih source lain, audit source tersebut sebagai versi terpisah dan pertahankan status kegagalannya jika versi itu sudah terbukti gagal. Jangan menggabungkan SP dengan nama sama tetapi kontrak berbeda. Jika user mengirim source baru, periksa apakah itu benar-benar versi yang hendak dituning.

Berikan full SP `.sql` bila diminta melakukan perbaikan, bukan hanya potongan patch. Pertahankan schema/procedure name, parameter, batch syntax yang kompatibel, SET options, komentar penting dan seluruh result set. Jangan menyertakan script destructive atau permanent index tak disetujui. Gunakan encoding yang sesuai (misalnya UTF-8 BOM jika diperlukan), nama file versi/tahap jelas, dan cek file benar-benar ada sebelum membuat link. Jangan mengarang file, ukuran, jumlah baris, atau link. Lakukan diff terhadap checkpoint; verifikasi bahwa perubahan berada pada scope yang disebut, SQL memenuhi seluruh larangan skill dan user, dan kode tidak terpotong. SQL syntax yang belum dijalankan harus ditandai sebagai validasi statis, bukan lulus uji database.

Minta user deploy ke database yang tepat dan jalankan actual execution plan (SSMS Ctrl+M) dengan parameter yang sama. Jika dibutuhkan, sertakan `SET STATISTICS IO, TIME ON` pada script pengujian, bukan sebagai perubahan default pada SP. Bandingkan beberapa eksekusi representatif dengan cache/data/client sebanding; jangan menjanjikan kecepatan atau membuat estimasi benchmark seolah hasil aktual.

## 6. Kriteria penerimaan

Bandingkan baseline/checkpoint dengan aktual baru, menggunakan statement text dan object/tujuan untuk mencocokkan tahap (StatementId bisa berubah). Catat minimal: mismatch count dan detail seluruh mismatch, operator dengan counter valid, DOP, CPU/elapsed statement, logical/physical reads, output counts, dan anomali. Bila mismatch baru muncul, laporkan dan selesaikan sebelum menyatakan zero mismatch. Target zero mismatch hanya berlaku pada eksekusi yang diuji, bukan seluruh kombinasi parameter.

Validasi kontrak hasil: semua result set, jumlah dan urutan kolom, nama, tipe/presisi/scale, nilai, NULL, duplikasi, sorting sesuai ORDER BY, error/validasi, serta security. Row count yang sama tidak membuktikan nilai sama. Uji dengan data snapshot konsisten, parameter NULL/opsional, tanggal batas, tidak ada data, history overlap, nullable key, dan kasus representatif lainnya sesuai SP. Bila memungkinkan bandingkan hasil lengkap secara multiset (termasuk multiplicity; EXCEPT saja tidak cukup), dan urutan jika dijamin. Jangan menyatakan equivalence penuh jika hanya tersedia actual plan.

- Syarat wajib: semua access operator internal yang dapat dibandingkan memiliki RowsRead = RowsOut, nol mismatch, dan seluruh larangan dipenuhi. Perlakukan bitmap dengan selisih sebagai mismatch access operator walaupun jumlah keluaran laporan sama. Serial execution tetap menjadi target dan parallelism harus dievaluasi serta dilaporkan.
- Syarat performa: bandingkan beberapa eksekusi dengan total IO, CPU, elapsed, dan overhead tempdb. Jika metrik yang ditargetkan gagal membaik, pertahankan checkpoint. Jika metrik itu membaik tetapi biaya lain naik, minta keputusan hanya untuk trade-off performa setelah semua syarat wajib serta kontrak hasil terpenuhi.
- Gate correctness: kontrak hasil dan security tetap sama; jika belum diuji, tandai pending.

Jika user menyatakan cukup, berhenti. Sebutkan checkpoint terakhir yang benar-benar terverifikasi, batas pengujian, serta status revisi yang belum diuji. Jangan mengklaim tahap baru berhasil hanya karena user menyatakan cukup.

## 7. Format jawaban

Gunakan ringkasan singkat, tabel angka dengan satuan dan sumber, serta langkah berikutnya yang konkret. Untuk audit: tampilkan versi, seluruh mismatch, DOP/hint, bottleneck dan perubahan terhadap checkpoint, lalu status validation. Untuk perbaikan: tampilkan link full SQL yang telah dibuat, perubahan inti, hipotesis, target aktual dan risiko. Pisahkan hasil aktual dari target/estimasi. Operator tanpa counter dicatat N/A. Jika data kurang, jelaskan keterbatasan dan berikan analisis yang didukung; jangan berpura-pura telah membaca seluruh plan.

## 8. V2 Advanced — mandatory programmatic workflow

Versi 2.0. Pertahankan seluruh aturan V1 di atas. Untuk XML lengkap, jalankan parser bundled `scripts/audit_plan.py` sebelum membuat klaim global. Gunakan Python 3.9+ (standard library, offline, tanpa koneksi SQL). Contoh:

```sh
python scripts/audit_plan.py baseline.sqlplan -o baseline.audit.json
python scripts/audit_plan.py candidate.sqlplan -o candidate.audit.json
python scripts/compare_audits.py baseline.audit.json candidate.audit.json
```

Review daftar `statements` untuk menentukan scope secara eksplisit. Jika batch pertama terbukti hanya lookup UserId di luar SP, ulangi dengan `--exclude 1:1`; jangan otomatis mengecualikan batch pertama pada semua plan. ID `batch:ordinal` adalah kunci lokal parser, bukan StatementId SQL Server. Laporkan excluded scope, fingerprint sumber, jumlah operator lengkap, status `equal`, `mismatch`, `incomplete`, `na`, `not_executed`, `no_runtime`. Missing read pada thread aktif tidak boleh dianggap nol. Parser menyimpan predicate, seek/residual, object, IO, DOP, warnings, memory grants, waits, runtime/compiled parameters jika tersedia. Periksa plan asli bila format/operator tidak didukung. Flag regex hint pada statement text adalah petunjuk untuk review (komentar/string dapat memicu false positive); jangan menyimpulkan ada hint tanpa memeriksa konteks. Script bukan SQL parser atau query optimizer. Jangan mengklaim bahwa semua counter tersedia atau bahwa parser mendeteksi semua jenis masalah; audit manually status/warnings dan statement tanpa QueryPlan (mis. control flow). Jangan menyimpan data sensitif ke paket skill atau menyebarkan audit JSON tanpa izin.

Bandingkan output menggunakan `scripts/compare_results.py` pada capture JSON lossless dari test harness; format dan batasannya ada di `references/advanced-validation.md`. Script tidak mengeksekusi SP atau membuktikan kesamaan untuk parameter yang tidak diuji. Gunakan protokol referensi tersebut untuk dependency mapping, cardinality, skew, parameter sensitivity, concurrency, regression, dan checkpoint. Query metadata opsional ada di `references/metadata.sql`; jangan mengeksekusi tanpa akses/izin yang sesuai. Bila tidak bisa menjalankan Python atau SQL Server, laporkan mana yang tidak diuji dan berikan langkah yang dapat dilakukan user; jangan mengganti bukti dengan perkiraan.

Jalankan unit test `python -m unittest discover -s tests -v` dari root skill untuk memeriksa parser/comparator. Audit dan perbandingan plan nyata tetap diperlukan untuk setiap SP. Kriteria penerimaan V1 tetap berlaku, termasuk satu eksperimen per tahap dan larangan FORCESEEK/RECOMPILE/global MAXDOP.
