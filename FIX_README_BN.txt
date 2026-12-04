PGH Slider + Logo Fix
1. ZIP Extract করুন। একই ফোল্ডারের index.html এবং admin.html ব্যবহার করুন।
2. চারটি স্লাইডের ছবি assets/sliders/ ফোল্ডারে আগে থেকেই আছে।
3. Admin > Hero Slider > 'চারটি Slider ছবি পুনরায় বসান' চাপুন (যদি আগে ফাঁকা/ভাঙা স্লাইড সেভ করা থাকে)।
   সতর্কতা: এই বাটন বর্তমান স্লাইড তালিকা প্রতিস্থাপন করবে। অন্যান্য তথ্য অপরিবর্তিত থাকবে।
4. Homepage Refresh করুন। Slider auto rotate 5 seconds by default, Prev/Next works.
5. Logo default: assets/pgh-icon.png; Header CSS responsive updated.
6. IndexedDB upload একই origin/browser-এ কাজ করে। file:// ব্যবহার করলে ব্রাউজার অনুযায়ী ব্যর্থ হতে পারে।
   স্থায়ী ব্যবহারের জন্য server + secure CMS প্রয়োজন।
7. JSON Backup-এ IndexedDB-তে সংরক্ষিত আসল ছবি অন্তর্ভুক্ত নয়।
