"""Stop word bahasa Indonesia (kata tugas, satuan takaran, dan kata kerja umum resep) untuk TF-IDF.
Disusun peneliti; kata teknik memasak yang membedakan (goreng, rebus, kukus, bakar, panggang) sengaja tidak dibuang."""
STOPWORDS_ID = """
ada adalah agar akan aku atau bagian bahan bahan-bahan baru beberapa belum biar bisa boleh buat cara cukup dalam dan dapat
dari demikian dengan di dia dulu harus hingga ini itu jadi jangan jika juga kalau kami kamu karena ke kemudian kita lagi
lain lalu lebih mau maka masih mereka misal nanti oleh pada para pun saat saja sama sampai sangat satu saya sebelum
sedang sedikit sehingga sekali selama semua sendiri seperti setelah sudah supaya tadi tanpa tapi tetapi untuk yaitu yang
aduk adukaduk angkat diamkan masak masukkan tambahkan siapkan sajikan siap sajikan tiriskan tuang campur cuci bersih
haluskan iris potong-potong sisihkan tunggu matang menit jam api kecil sedang besar sebentar hingga sambil sesekali
secukupnya sesuai selera buah butir siung lembar batang ruas sdm sdt gram gr ml liter lt bungkus sachet ekor potong kg ons
cm gelas cup mangkok piring panci wajan biji genggam papan bks pcs sejumput secubit uk ukuran
""".split()
