PGH নতুন সংস্করণ — ৫ ডিসেম্বর ২০২৬

যুক্ত হয়েছে:
১. হোমপেজে ক্লিকযোগ্য নতুন Services কার্ড, আলাদা Services Listing ও Detail পেজ।
২. Dental & Oral Health বিভাগ (Dental X-ray সহ)।
৩. Events & Media Gallery: প্রতিটি ইভেন্টের আলাদা পেজ, ছবি ও ভিডিও লিংক।
৪. pgh-modules-admin.html থেকে Add/Edit/Delete/Show/Hide/Up/Down এবং বাংলা-ইংরেজি লেখা।
৫. পূর্বের index.html ও admin.html এবং চিকিৎসক তথ্যের মূল ডেটা অক্ষত রাখা হয়েছে।

সীমাবদ্ধতা:
- এই সংস্করণ Browser LocalStorage ও IndexedDB নির্ভর। অনলাইনে একাধিক ডিভাইসে Sync করতে সার্ভার লাগবে।
- ভিডিও সরাসরি ব্রাউজারে সংরক্ষণ করা হয় না; HTTPS ভিডিও লিংক যুক্ত করা যায়।
- পুরোনো সম্পাদিত তথ্য পেতে পূর্বের PGH_COMPLETE_BACKUP_2026-12-05.json ব্যাকআপটি আগের ব্রাউজারে Restore করতে হবে; ZIP নিজে সেই LocalStorage/IndexedDB পরিবর্তন করে না।
- নতুন ছবি বা ইভেন্ট যোগ করার পরে আবার Complete Backup Export করুন।
- ডেন্টাল চিকিৎসকের সঠিক প্রোফাইল ও অন্যান্য নির্দিষ্ট চিকিৎসাসমূহ Admin থেকে যাচাই করে যুক্ত করুন।
- Hybrid Hero Video Slider এখনো যুক্ত করা হয়নি; এটি পরবর্তী ধাপ।
- প্রকৃত ব্রাউজারে পূর্ণ End-to-End পরীক্ষা এখনো বাকি।
