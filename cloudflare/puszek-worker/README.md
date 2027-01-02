# Puszek na Cloudflare — plan B bez Vercela i bez klucza

Jeśli Vercel nie pozwala dodać zmiennych z kluczem, Puszek może działać
na darmowym Cloudflare Workerze. Model to **Workers AI** (binding `AI`):
nie ma żadnego klucza API, nie trzeba karty. Darmowy limit to
10 000 neuronów na dobę — w praktyce kilkadziesiąt odpowiedzi dziennie;
po jego przekroczeniu Puszek chwilowo nie odpowiada, strona działa normalnie
i nie ma automatycznych opłat na planie darmowym.

Baza wiedzy nie wymaga wgrywania: Worker sam pobiera mapę kursu
`llms-full.txt` ze strony cartesianschool.org (PL/EN/po rusku) i trzyma ją
w pamięci przez 6 godzin, więc linki do lekcji są zawsze aktualne.

Widżet na stronie woła Workera przez CORS — dozwolone są tylko adresy
`https://cartesianschool.org` i `https://www.cartesianschool.org`.

## Droga 1: panel Cloudflare (bez instalowania czegokolwiek)

1. Załóż darmowe konto na https://dash.cloudflare.com (Sign up).
2. Po lewej wybierz **Workers & Pages** → **Create** → **Create Worker**.
3. Nazwij Workera `puszek` i kliknij **Deploy** (na razie z przykładowym kodem).
4. Kliknij **Edit code**, usuń przykładowy kod i wklej całą zawartość pliku
   `src/index.js` z tego folderu. Kliknij **Deploy**.
5. Wróć do Workera → **Settings** → **Bindings** → **Add** → **Workers AI**.
   Nazwa zmiennej (Variable name) ma być dokładnie: `AI`. Zapisz / Deploy.
6. Skopiuj adres Workera — wygląda tak:
   `https://puszek.<twoja-nazwa>.workers.dev`
7. Powiedz Puszkowi na czacie ten adres. Wpiszemy go w widżet na stronie
   (`window.PUSZEK_ENDPOINT`) i wdrożymy stronę — Ty nic więcej nie robisz.

## Droga 2: wrangler (z komputera)

```bash
cd cloudflare/puszek-worker
npx wrangler login
npx wrangler deploy
```

`wrangler.toml` sam ustawia binding Workers AI i model. Po wdrożeniu
wrangler wypisze adres `https://puszek.<twoja-nazwa>.workers.dev` —
podaj go Puszkowi na czacie, jak w drodze 1.

## Sprawdzenie

Otwórz adres Workera w przeglądarce — powinien pokazać:
`{"ok":true,"service":"puszek"}`.

## Uwagi

- Model zmieniasz zmienną `PUSZEK_MODEL` (Settings → Variables, albo
  `[vars]` w `wrangler.toml`). Domyślnie Llama 3.3 70B.
- Limity Puszka: pytanie maks. 1200 znaków, 30 pytań na 10 minut z jednego
  adresu IP. Treść pytań nie jest zapisywana.
- Bez bindingu `AI` Puszek odpowiada, że jeszcze śpi — strona działa normalnie.
