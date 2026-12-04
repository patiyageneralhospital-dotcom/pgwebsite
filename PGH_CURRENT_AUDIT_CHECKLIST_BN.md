# PGH ওয়েবসাইট — কোড অডিট ও করণীয় চেকলিস্ট
তারিখ: ০২ ডিসেম্বর ২০২৬
উৎস: PGH_All_40_Doctors_Photos_Profiles_Admin_2026.zip

## নিশ্চিতভাবে যাচাই
- [x] ZIP আর্কাইভ পড়া যায়; ফাইল নষ্ট নয়।
- [x] ১৭টি HTML পেজ এবং ৩০টি JavaScript ফাইল রয়েছে।
- [x] ৪০টি ইউনিক Doctor ID; ৩৭টি active, ৩টি draft/hidden।
- [x] ৪০টি প্রধান ছবির ফাইল ম্যাপিংয়ে নির্দেশিত স্থানে আছে।
- [x] HTML-এর স্থানীয় script, stylesheet ও image reference-এ অনুপস্থিত ফাইল পাওয়া যায়নি।
- [x] সব JavaScript ফাইল node --check-এ syntax পরীক্ষায় উত্তীর্ণ।
- [x] Doctors Directory-তে বিভাগ ফিল্টার নির্বাচন ও বাংলা-ইংরেজি সার্চ সংশোধন করা হয়েছে।
- [x] Admin-এর নিচের ডানদিকে একটির ওপর আরেকটি ভাসমান লিংক সমস্যা সংশোধন করা হয়েছে।

## যাচাই বাকি / উন্নয়ন প্রয়োজন
- [ ] ৪০ চিকিৎসকের ডিগ্রি, BMDC, পদবি, বিভাগ ও চেম্বার সময় হাসপাতালের রেকর্ডে যাচাই।
- [ ] Dr. Prabal Chakraborty, Dr. Sazzat Osmant ও Dr. Md. Abu Sufian Faisal-এর বিস্তারিত তথ্য পূরণ; বর্তমানে hidden।
- [ ] কিছু চিকিৎসকের chamber days, end time, BMDC এবং designation অনুপস্থিত।
- [ ] বাস্তব Chrome/Android browser-এ Add/Edit/Delete/Show-Hide ও Doctor Profile navigation পরীক্ষা।
- [ ] Homepage, Doctors, Profile, Appointment, Admin-এর responsive layout পরীক্ষা।
- [ ] Bengali/English অনুবাদ ও dynamic CMS field পরীক্ষা।
- [ ] LocalStorage ও IndexedDB-এর সম্পূর্ণ media-inclusive backup/restore যাচাই; সাধারণ JSON ব্যাকআপে IndexedDB ছবি থাকে না।
- [ ] Production login, authorization, HTTPS, central database, media storage, audit logs ও backup।
- [ ] Online Appointment: প্রকৃত booking backend ও confirmation।
- [ ] Online Reports: secure patient identity verification ও authorized lab integration।
- [ ] সব হাসপাতাল ফোন, ঠিকানা, সেবা, চিকিৎসক schedule ও প্যাকেজের মূল্য যাচাই।

## গুরুত্বপূর্ণ সতর্কতা
এটি একটি local prototype, production-ready হাসপাতাল সফটওয়্যার নয়।
ZIP-এ ব্রাউজারের পূর্বে সংরক্ষিত localStorage/IndexedDB data স্বয়ংক্রিয়ভাবে আসে না।
নতুন ZIP চালুর আগে আগের browser data backup নিন; পুরোনো ফাইল মুছবেন না।
রোগীর ব্যক্তিগত তথ্য বা আসল লগইন পাসওয়ার্ড এই ডেমোতে রাখবেন না।
