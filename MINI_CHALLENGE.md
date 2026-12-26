# Panduan Mini Challenge

1. [Menyusul: jawaban langkah latihan](#1-menyusul-jawaban-langkah-latihan)
2. [Tantangannya](#2-tantangannya)
3. [Membuat tool, langkah demi langkah](#3-membuat-tool-langkah-demi-langkah)
4. [Contoh solusi lainnya](#4-contoh-solusi-lainnya)
5. [Bantuan untuk tool buatanmu](#5-bantuan-untuk-tool-buatanmu)
6. [Ada yang error?](#6-ada-yang-error)

Jalankan semua perintah di dalam folder proyek. Kalau memakai Git Bash, gunakan versi macOS dan Linux, tetapi ganti `.venv/bin/python` dengan `.venv/Scripts/python.exe`.

## 1. Menyusul: jawaban langkah latihan

Di proyek ini kedua langkah latihan sudah selesai, jadi kamu bisa langsung memulai tantangan dari sini. Isi `agent/.env` dulu, atau salin dari proyek beginner milikmu.

**Langkah 1.** Di `agent/agent.py`, tidak ada lagi `#` di depan `list_food,`.

**Langkah 2.** `tools/search_menu.py` sudah punya `@tool` dan deskripsi yang jelas:

```python
@tool
def search_menu(query: str) -> dict:
    """Find dishes that match a craving, such as "something spicy".

    Call it when the user describes what they feel like eating.
    """
```

Kalimatmu sendiri juga boleh. Deskripsi yang baik menjelaskan **apa** yang dilakukan tool dan **kapan** tool itu dipakai.

**Kenapa ada dua tool menu?** `list_food` menampilkan seluruh menu. `search_menu` mencari yang paling cocok, dan bisa membaca deskripsi tiap hidangan.

## 2. Tantangannya

**Tugasnya.** Warung Nirmala punya program keanggotaan bernama Nirmala Member. Dalam tim berisi 2 atau 3 orang, buat **satu tool baru** yang memakai data member untuk menyelesaikan masalah nyata bagi member atau pemilik warung.

**Datanya.** `data/members.json` berisi 15 member dan semua pembelian mereka selama November 2026, lengkap dengan poin dan kupon yang bisa ditukar dengan poin. Buka `data/members.xlsx` untuk melihat data yang sama dalam bentuk spreadsheet.

**Aturannya**

- Tool kamu harus memakai data member. Data menu juga boleh dipakai.
- Tidak boleh menambah package atau memakai API lain.
- Boleh dibantu AI, tetapi setiap anggota tim harus bisa menjelaskan kodenya.

**Penilaian**

| Yang dilihat juri | Poin |
|---|---|
| Berjalan langsung: output menampilkan tool kamu dan jawabannya benar | 30 |
| Agent memakai tool kamu untuk pertanyaan yang tepat, dan hanya untuk itu | 25 |
| Tim kamu bisa menjelaskan cara kerjanya | 25 |
| Idenya berguna atau seru | 20 |

## 3. Membuat tool, langkah demi langkah

Kita akan membuat `check_points`, tool yang memberi tahu member berapa poin mereka dan kupon apa saja yang bisa dipakai. **Ini hanya contoh, jadi tool untuk lomba harus berbeda.** Baru belajar coding? Ikuti saja, dan di akhir kamu akan punya tool yang berfungsi.

### Langkah 1. Pilih satu pertanyaan

Mulai dari pertanyaan yang mungkin diajukan member atau pemilik warung. Contoh kita:

> "Saya member NRM-001. Berapa poin saya?"

### Langkah 2. Tulis fungsinya

Buka `tools/my_tool.py`, lalu ganti fungsi `my_tool`, dari `@tool` sampai akhir file, dengan kode ini:

```python
@tool
def check_points(member_id: str) -> dict:
    """Show a member's points and the coupons they can swap them for.

    Call it when a member asks about their points or coupons. `member_id`
    looks like NRM-001. If the user gives no member ID, ask for it.
    """
    data = json.loads(MEMBERS_FILE.read_text(encoding="utf-8"))
    for member in data["members"]:
        if member["member_id"] == member_id.upper().strip():
            points = member["points_balance"]
            coupons = [c["code"] for c in data["program"]["coupons"] if c["points"] <= points]
            return {"name": member["name"], "points": points, "coupons_you_can_use": coupons}
    return {"message": f"No member with ID {member_id}"}
```

| Bagian | Fungsinya |
|---|---|
| `@tool` | Mengubah fungsi menjadi tool |
| `check_points` | Nama yang dilihat model |
| `member_id: str` | Nilai yang diisi model dari pertanyaan |
| Teks di dalam `"""` | Memberi tahu model kapan tool ini dipakai |
| Kode di bawahnya | Membaca data member dan mencari member yang cocok |
| `return` | Mengirim hasilnya kembali ke model |

### Langkah 3. Tes tanpa agent

Tes ini tidak mengurangi kuota API kamu:

**Windows**

```bat
.venv\Scripts\python.exe -c "from tools.my_tool import check_points; print(check_points('NRM-001'))"
```

**macOS dan Linux**

```bash
.venv/bin/python -c "from tools.my_tool import check_points; print(check_points('NRM-001'))"
```

Hasilnya harus seperti ini:

```text
{'name': 'Budi Santoso', 'points': 466, 'coupons_you_can_use': ['POTONG5K', 'POTONG10K', 'POTONG20K']}
```

### Langkah 4. Nyalakan tool

Di `agent/agent.py`, hapus `#` di depan `my_tool,`. Biarkan namanya tetap `my_tool`: itu nama filenya, dan Strands akan menemukan fungsi kamu di dalamnya.

### Langkah 5. Tanya agent

**Windows**

```bat
.venv\Scripts\python.exe run.py "Saya member NRM-001. Berapa poin saya?"
```

**macOS dan Linux**

```bash
.venv/bin/python run.py "Saya member NRM-001. Berapa poin saya?"
```

Cari baris ini, diikuti jawaban yang menyebut 466 poin:

```text
Tool call: check_points({"member_id": "NRM-001"})
```

### Langkah 6. Coba kecoh agent

Ajukan pertanyaan yang **tidak** membutuhkan tool kamu, misalnya `"Hari ini hari apa?"`. Lalu tanyakan `"Berapa poin saya?"` tanpa ID: agent seharusnya menanyakan ID member kamu. Kalau agent memilih tool yang salah, perjelas deskripsimu.

## 4. Contoh solusi lainnya

`tools/examples.py` berisi lima tool lain yang sudah jadi dan memakai data member. Tunjukkan satu atau dua kalau ada tim yang buntu, atau untuk memberi gambaran ide yang bagus.

| Tool | Untuk | Coba tanyakan | Yang ditunjukkan |
|---|---|---|---|
| `member_summary` | member | "Saya NRM-001. Biasanya saya pesan apa?" | Menghitung dari riwayat pembelian member |
| `best_coupon` | member | "Saya NRM-015 dan total pesanan saya 45000. Kupon mana yang sebaiknya saya pakai?" | Memakai dua nilai dan menerapkan aturan kupon |
| `best_sellers` | pemilik | "Menu apa yang paling laris di bulan November?" | Menjumlahkan semua pembelian dari semua member |
| `top_members` | pemilik | "Siapa pelanggan terbaik saya?" | Membuat peringkat member |
| `members_to_win_back` | pemilik | "Member mana yang sudah dua minggu tidak datang?" | Mengolah tanggal |

Untuk mencobanya, hapus `#` di depan `examples,` di `agent/agent.py`.

Untuk mengetes salah satunya tanpa agent, seperti di langkah 3:

**Windows**

```bat
.venv\Scripts\python.exe -c "from tools.examples import best_coupon; print(best_coupon('NRM-015', 45000))"
```

**macOS dan Linux**

```bash
.venv/bin/python -c "from tools.examples import best_coupon; print(best_coupon('NRM-015', 45000))"
```

### Tiga tool yang mengubah data

Tool di atas hanya membaca data member. Tiga tool ini juga **menyimpan** perubahan ke `data/members.json`, sehingga pertanyaan berikutnya memakai data yang sudah berubah.

| Tool | Untuk | Coba tanyakan | Yang ditunjukkan |
|---|---|---|---|
| `redeem_coupon` | member | "Saya NRM-003. Tolong tukarkan poin saya dengan POTONG5K." | Memeriksa aturan sebelum menyimpan |
| `record_purchase` | kasir | "Catat pembelian untuk NRM-013: 2 Es Teh Manis dan 1 Soto Ayam." | Memakai data menu dan data member sekaligus |
| `gift_points` | member | "Saya NRM-001. Berikan 50 poin saya ke NRM-013." | Mengubah dua member sekaligus |

**Buat salinan datanya dulu**, supaya hasil percobaanmu bisa dibatalkan:

**Windows**

```bat
copy data\members.json data\members-copy.json
```

**macOS dan Linux**

```bash
cp data/members.json data/members-copy.json
```

Untuk membatalkan, jalankan perintah yang sama dengan posisi kedua nama file ditukar. Spreadsheet tidak ikut berubah saat tool menyimpan data.

**Mulai dari fungsi pembantunya.** Di `tools/my_tool.py`, ganti fungsi `my_tool`, dari `@tool` sampai akhir file, dengan kode ini. Ketiga tool membutuhkannya:

```python
def load_members() -> dict:
    """Read the member data. Not a tool: the agent cannot call it."""
    return json.loads(MEMBERS_FILE.read_text(encoding="utf-8"))


def save_members(data: dict) -> None:
    """Write the changed member data back to the file."""
    text = json.dumps(data, indent=2, ensure_ascii=False)
    MEMBERS_FILE.write_text(text + "\n", encoding="utf-8")


def find_member(data: dict, member_id: str) -> dict | None:
    """The member with this ID, or None."""
    for member in data["members"]:
        if member["member_id"] == member_id.upper().strip():
            return member
    return None
```

Lalu tambahkan satu atau beberapa tool berikut di bawahnya, dan nyalakan `my_tool,` di `agent/agent.py`.

**1. `redeem_coupon`: menukar poin dengan kupon**

```python
@tool
def redeem_coupon(member_id: str, coupon_code: str) -> dict:
    """Swap a member's points for a coupon. This takes the points away.

    Call it only when a member clearly asks to redeem or use a coupon, not
    when they only ask about their points. `member_id` looks like NRM-001 and
    `coupon_code` looks like POTONG5K. If one is missing, ask for it.
    """
    data = load_members()
    member = find_member(data, member_id)
    if member is None:
        return {"message": f"No member with ID {member_id}"}

    for coupon in data["program"]["coupons"]:
        if coupon["code"] == coupon_code.upper().strip():
            if member["points_balance"] < coupon["points"]:
                missing = coupon["points"] - member["points_balance"]
                return {"message": f"Not enough points: {missing} more needed"}
            member["points_balance"] -= coupon["points"]
            save_members(data)
            return {
                "name": member["name"],
                "coupon": coupon["code"],
                "discount": coupon["discount"],
                "points_left": member["points_balance"],
            }
    return {"message": f"No coupon called {coupon_code}"}
```

**2. `record_purchase`: menyimpan pesanan baru dan menambah poin**

```python
from datetime import datetime  # put this with the other imports at the top


@tool
def record_purchase(member_id: str, dishes: list[str]) -> dict:
    """Save a new purchase for a member and add the points they earn.

    Call it only when the cashier asks to record or save an order. `member_id`
    looks like NRM-001. Put every dish in `dishes` once per portion, so two
    iced teas are ["Es Teh Manis", "Es Teh Manis"].
    """
    data = load_members()
    member = find_member(data, member_id)
    if member is None:
        return {"message": f"No member with ID {member_id}"}
    if not dishes:
        return {"message": "The order is empty"}

    menu = {dish["name"].lower(): dish for dish in rag.list_items(rag.ensure_index())}
    items = {}
    for name in dishes:
        dish = menu.get(name.lower().strip())
        if dish is None:
            return {"message": f"{name} is not on the menu. Nothing was saved"}
        price = int(dish["price"].replace("Rp", "").replace(".", ""))
        item = items.setdefault(dish["name"], {"name": dish["name"], "qty": 0, "price": price})
        item["qty"] += 1

    total = sum(item["qty"] * item["price"] for item in items.values())
    points = total // 1000  # 1 point for every Rp 1.000 paid
    number = 1 + sum(len(m["transactions"]) for m in data["members"])
    now = datetime.now()
    member["transactions"].append({
        "transaction_id": f"TRX-{number:04d}",
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M"),
        "items": list(items.values()),
        "subtotal": total,
        "coupon": None,
        "discount": 0,
        "total": total,
        "points_earned": points,
        "points_used": 0,
    })
    member["points_balance"] += points
    save_members(data)
    return {
        "transaction_id": f"TRX-{number:04d}",
        "name": member["name"],
        "total": total,
        "points_earned": points,
        "points_balance": member["points_balance"],
    }
```

Pembelian baru memakai tanggal hari ini. Karena itu, `best_sellers` dan `top_members` di `tools/examples.py`, yang menamai hasilnya "November 2026", akan ikut menghitungnya. Batalkan percobaanmu sebelum menunjukkan kedua tool itu.

**3. `gift_points`: memberi poin ke teman**

```python
@tool
def gift_points(from_id: str, to_id: str, points: int) -> dict:
    """Move points from one member to another. This changes both balances.

    Call it only when a member clearly asks to give or send points. `from_id`
    is the member who gives and `to_id` is the one who receives. Both look
    like NRM-001. If one is missing, ask for it.
    """
    data = load_members()
    giver = find_member(data, from_id)
    friend = find_member(data, to_id)
    if giver is None or friend is None:
        return {"message": "One of the member IDs does not exist"}
    if giver is friend:
        return {"message": "You cannot give points to yourself"}
    if points <= 0:
        return {"message": "Give at least 1 point"}
    if giver["points_balance"] < points:
        return {"message": f"Not enough points: you have {giver['points_balance']}"}

    giver["points_balance"] -= points
    friend["points_balance"] += points
    save_members(data)
    return {"from": giver["name"], "to": friend["name"], "points": points,
            "your_points_left": giver["points_balance"]}
```

**Bahan diskusi:** ketiga tool ini percaya pada ID member apa pun yang diketik pengguna. Di aplikasi sungguhan, siapa yang boleh memakai poin seorang member, dan bagaimana cara memeriksanya? Selain itu, minta agent melakukan satu perubahan dalam satu waktu, karena dua perubahan yang bersamaan bisa saling menimpa.

## 5. Bantuan untuk tool buatanmu

**Biarkan pengguna memberi nilai.** Tulis nilainya di dalam tanda kurung beserta tipenya. Model akan mengisinya dari pertanyaan:

```python
def my_tool(member_id: str, order_total: int) -> dict:
```

Pakai `int` untuk angka dan `str` untuk teks. Sebutkan juga nilai itu di deskripsimu.

**Membaca data member.** `MEMBERS_FILE` di `my_tool.py` sudah mengarah ke `data/members.json`:

```python
data = json.loads(MEMBERS_FILE.read_text(encoding="utf-8"))
```

`data["program"]` berisi aturan poin dan kupon, sedangkan `data["members"]` berisi para member. Buka `data/members.xlsx` untuk melihat semua kolomnya. Harga di data member sudah berupa angka.

**Memakai data menu juga.** `rag.list_items(rag.ensure_index())` memberikan semua hidangan. Harga di menu berupa teks, misalnya `"Rp 22.000"`. Kode ini mengubahnya menjadi angka `22000`:

```python
int(dish["price"].replace("Rp", "").replace(".", ""))
```

**Kembalikan hanya yang dibutuhkan pertanyaan.** Mengembalikan seluruh isi file membuat agent lambat dan lebih banyak memakai kuota. Seorang member juga tidak boleh melihat pembelian member lain.

**Tangani kondisi "tidak ditemukan".** Kembalikan pesan yang jelas, misalnya `{"message": "No member with ID NRM-099"}`, supaya agent tidak perlu menebak.

**Sebelum presentasi**, pastikan semua anggota tim bisa menjawab:

- Bagaimana model tahu kapan harus memakai tool kamu?
- Apa yang dikembalikan tool kamu?
- Apa yang terjadi kalau `@tool` dihapus?

## 6. Ada yang error?

| Yang kamu lihat | Yang harus dilakukan |
|---|---|
| `error: typing mistake in ...` | Buka file dan baris yang disebutkan. Cari `:`, `"`, atau tanda kurung yang kurang |
| `unrecognized tool specification`, atau error panjang yang berisi `must contain @tool` | `@tool` belum ada di atas fungsimu |
| `Tool call: (none)` | Pastikan `#` di `agent/agent.py` sudah dihapus dan filenya sudah disimpan. Lalu perjelas deskripsimu |
| `cannot import name 'search_menu'` | Nama fungsinya berubah. Kembalikan menjadi `search_menu`; hanya tool buatanmu di `my_tool.py` yang boleh diberi nama baru |
| Tool yang dipanggil salah | Tulis di deskripsi kapan tool itu dipakai dan kapan tidak |
| Tool dipanggil tetapi jawabannya salah, atau agent menyebut ada error | Tes fungsinya tanpa agent, seperti di bagian 3, langkah 3 |
| `RateLimitError` atau `429` | Tunggu satu menit, lalu coba lagi. Kalau masih muncul, kuota harian mungkin sudah habis: key OpenRouter gratis hanya mendapat 50 request per hari, sekitar 25 pertanyaan. Pakai key milik teman satu tim |
| `LLM_API_KEY is not set` | Isi `agent/.env` |
