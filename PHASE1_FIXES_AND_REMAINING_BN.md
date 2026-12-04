# PGH ওয়েবসাইট — পর্যায় ১ বাস্তব অডিট ও সংশোধন (০২ ডিসেম্বর ২০২৬)

## এই সংস্করণে করা হয়েছে
- ৪০ জন চিকিৎসকের seed ডেটা পুনরায় পার্স করে পরীক্ষা।
- 3টি প্রোফাইলে Public active থাকা সত্ত্বেও ‘লুকানো আছে’ লেখা বিভ্রান্তিকর Admin note সংশোধন।
- যাচাই বাকি থাকা প্রকাশিত প্রোফাইলে `admin_review_required` চিহ্ন যোগ।
- `DOCTOR_DATA_REVIEW_2026.csv`-এ প্রতি চিকিৎসকের অসম্পূর্ণ তথ্যের তালিকা তৈরি।
- ছবি ফাইল অনুপস্থিত: 0।

## ডেটা পরিসংখ্যান
- মোট চিকিৎসক: 40।
- Public active flag: 37।
- Hidden: 3।
- ডিগ্রি অনুপস্থিত: 3।
- বিভাগ অনুপস্থিত: 3।
- চেম্বারের দিন অনুপস্থিত: 39।
- BMDC অনুপস্থিত: 31।

## গুরুত্বপূর্ণ: অসমাপ্ত কাজ
- Chrome/Android-এ end-to-end টেস্ট এই পর্যায়ে করা হয়নি।
- ছবি ও নামের প্রকৃত পরিচয় হাসপাতাল কর্তৃক যাচাই করা আবশ্যক।
- Server, HTTPS, production login, database, report integration ও confirmed appointment এখনও তৈরি হয়নি।
- পুরোনো browser localStorage/IndexedDB নতুন ZIP-এ স্বয়ংক্রিয়ভাবে আসে না; আপডেটের আগে backup নিন।
- রোগীর সংবেদনশীল তথ্য লোকাল ডেমোতে সংরক্ষণ করবেন না।

## সংশোধিত রেকর্ড
- Dr. Soumen Mitra: contradictory hidden note corrected
- Dr. Muhammad Humayun Rashid Chowdhury: contradictory hidden note corrected
- Dr. A.B.M. Abu Sufian: contradictory hidden note corrected
