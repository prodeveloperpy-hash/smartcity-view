# Smart City View — helper notes

College project: colony records for plots, shops, buyers, and installments.
Live site: https://smartcity-view.vercel.app
GitHub: https://github.com/prodeveloperpy-hash/smartcity-view

Naye PC par `Start Smart City View.bat` par double-click karo. Pehli dafa Python aur libraries khud lag jayengi, phir browser khul jayega: http://127.0.0.1:5000

## Teen users

| User | Login | Kya dekhta hai |
|---|---|---|
| Aam user | Login nahi | Home, About, Master Plan, Residential, Commercial, Contact. CNIC, phone, password nahi dikhte. |
| Admin | `admin` / `admin123` | Poori inventory, allot, transfer, status, add, edit, delete. |
| Member | `ahmad` / `member123` | Sirf apni property. Demo plot A-01 hai. |

Admin sign in: http://127.0.0.1:5000/login?role=admin
Member sign in: http://127.0.0.1:5000/login?role=member

## Colony

- 50 residential plots: blocks A–E, har block mein 10. Numbers `A-01` se `E-10`.
- 10 shops: `S-01` se `S-10`. Size 20 x 40 ft, price Rs 8,000,000, Commercial Front.
- Plot sizes cycle: 5 Marla Rs 3,500,000, 10 Marla Rs 6,500,000, 1 Kanal Rs 12,000,000.
- Mosque aur park map par hain. Woh sale ke liye nahi hain.
- Map ka rang sale se nahi badalta.

Demo member Ahmad Raza, plot A-01, Registered, installment. Advance Rs 500,000, installment Rs 250,000, 3 years, remaining = price − advance.

## Admin desk

Sign in ke baad left menu:

1. **Dashboard** — counts aur recent transfers.
2. **Allot plot** — naya member banata hai aur sirf Available property deta hai.
   - Name, father name, CNIC `32203-1234567-1`, phone, optional email, username, password.
   - Payment: Full, ya Installments (advance, installment, years, agreement Active/Pending).
   - Full payment par advance = price aur remaining 0.
3. **Inventory** — search, Edit, Delete.
4. **Add property** — naya plot ya shop. Number jaise `A-11` ya `S-11`. Start status Available, owner nahi.
5. **Sale status** — Available, Registered, For Sale.
   - Owner wala plot Available nahi ho sakta.
   - Bina owner ke Registered ya For Sale nahi ho sakta.
6. **Transfer** — naya buyer login, purana member inactive. Property Registered rehti hai.

Delete payment plan aur transfer history bhi hata deta hai. Member account reh sakta hai, lekin property unlink ho jati hai. A-01 tab tak delete mat karo jab tak demo member chahiye.

## Naye PC par chalana

1. Zip extract karo, jaise `C:\SmartCityView`.
2. `Start Smart City View.bat` double-click.
3. Pehli dafa internet chahiye (Python 3.12 aur libraries).
4. Black window khuli rakho. Band karoge to site ruk jayegi.
5. Browser: http://127.0.0.1:5000

Agar Python install na ho sake, https://www.python.org/downloads/ se Python 3.12 lagao aur **Add python.exe to PATH** tick karo, phir bat dubara chalao.

Zip ke andar `.env` hai, is liye local site aur live site **ek hi Supabase database** use karti hain. Jo record yahan banega, live site par bhi aa jayega.

GitHub wali copy mein `.env` nahi hai (password public nahi hona chahiye). Clone ke baad site SQLite par chalegi jab tak `.env` na ho. Zip wala folder live database se juda hota hai.

## Folder

| File | Kaam |
|---|---|
| `app.py` | Pages aur admin/member rules |
| `db.py` | Tables, seed, Supabase connection |
| `templates/` | HTML |
| `public/static/` | CSS, JavaScript, photos |
| `requirements.txt` | Python libraries |
| `.env` | Database URL. Git par nahi jati. |
| `Start Smart City View.bat` | Naye PC par auto setup aur run |

Database tables: `admins`, `members`, `properties`, `payment_plans`, `transfers`.

## Live site

https://smartcity-view.vercel.app

Vercel project `smartcity-view` GitHub `master` se deploy hota hai. `DATABASE_URL` Vercel par secret hai. Naya code live tab hota hai jab `master` par push ho.
