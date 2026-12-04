পটিয়া জেনারেল হসপিটাল এন্ড ডায়াগনস্টিক — Homepage & CMS Preview (Nov 2026)

চালানোর নিয়ম
১. ZIP Extract করুন। PGH_Fixed_Website ফোল্ডারটি অক্ষত রাখুন।
২. index.html হলো Homepage, directory.html হলো বিভাগ/বিস্তারিত পেজ, admin.html হলো Content Management Demo।
৩. সর্বোত্তম ফলের জন্য একই local server (যেমন python -m http.server 8000) থেকে সব ফাইল চালান। তারপর http://localhost:8000/index.html এবং /admin.html খুলুন।
৪. একই Browser ও একই Website Origin-এ Admin পরিবর্তন করলে Homepage/Directory Refresh করার পর পরিবর্তন দেখা যাবে।
৫. Hero Slider-এর চারটি ছবিই assets/sliders/ ফোল্ডারে আছে।

সেকশন ক্রম
Hero Slider + Quick Services > Why PGH > Specialities > Packages > Patient Stories > News & Media > স্বাস্থ্যসঙ্গী > Health Blog > Management > Corporate Services > Map > Other Services/Doctors/About > Contact & Footer।

Admin Dashboard
Slides, Logo, Why PGH Text, Why PGH Cards, Specialities, Quick Icons, Services, Doctors, Packages, Stories, News, Health Companion, Health Blog, Management, Corporate Partners — Add/Edit/Delete/Show-Hide।
ছবি URL অথবা ছবি Upload (IndexedDB) আছে। JSON Backup স্থানীয় রেকর্ড রাখে; IndexedDB ছবির মূল bytes JSON Backup-এ থাকে না।

সীমাবদ্ধতা ও নিরাপত্তা
এটি একটি স্থানীয় কার্যকর ডেমো, production CMS নয়। Admin-এ নিরাপদ লগইন/Role, backend database, cloud object storage, audit log, public live sync এখনো নেই।
এক Browser-এর localStorage/IndexedDB পরিবর্তন অন্য ফোন/ডিভাইস বা লাইভ ওয়েবসাইটে পৌঁছায় না।
Online Report Portal/Online Booking Backend এখনো যুক্ত নয়। Report Portal-কে চালু বলে দেখানো হয়নি।
যে সেকশনে প্রকৃত তথ্য দেওয়া হয়নি সেখানে নমুনা/শূন্য অবস্থা দেখানো হয়। রোগীর গল্প প্রকাশের আগে সম্মতি নিন।
Google Map-এ প্রদর্শিত পিনের সঠিকতা লাইভে দেওয়ার আগে যাচাই করুন।
