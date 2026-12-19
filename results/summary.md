# Evaluation results

### Task A - English test set (38 sentences)

| System | Precision | Recall | F1 | Correction acc. | False corr. rate | Exact sentences |
|---|---|---|---|---|---|---|
| Baseline (dict + edit distance) | 0.788 | 0.684 | 0.732 | 0.632 | 0.008 | 22/38 |
| Proposed (context aware) | 0.886 | 0.816 | 0.849 | 0.684 | 0.000 | 27/38 |

| Category | Baseline exact | Proposed exact |
|---|---|---|
| non-word | 6/7 | 6/7 |
| real-word | 0/7 | 4/7 |
| multiple | 0/6 | 0/6 |
| proper-domain | 5/6 | 6/6 |
| ambiguous | 5/6 | 5/6 |
| correct | 6/6 | 6/6 |

Raw counts: baseline {'tp': 26, 'fp': 7, 'fn': 12, 'errors': 38, 'fixed': 24, 'ok_tokens': 256, 'false_corr': 2}

proposed {'tp': 31, 'fp': 4, 'fn': 7, 'errors': 38, 'fixed': 26, 'ok_tokens': 256, 'false_corr': 0}

### Parameter sensitivity (proposed, English set)

| Setting | Precision | Recall | F1 | Corr. acc. | False corr. |
|---|---|---|---|---|---|
| LAMBDA=0 | 0.886 | 0.816 | 0.849 | 0.474 | 0.000 |
| LAMBDA=1 | 0.886 | 0.816 | 0.849 | 0.553 | 0.000 |
| LAMBDA=2.5 | 0.886 | 0.816 | 0.849 | 0.658 | 0.000 |
| LAMBDA=4 (chosen) | 0.886 | 0.816 | 0.849 | 0.684 | 0.000 |
| LAMBDA=6 | 0.886 | 0.816 | 0.849 | 0.684 | 0.000 |
| TAU=0 | 0.886 | 0.816 | 0.849 | 0.684 | 0.008 |
| TAU=0.3 | 0.886 | 0.816 | 0.849 | 0.684 | 0.004 |
| TAU=0.55 (chosen) | 0.886 | 0.816 | 0.849 | 0.684 | 0.000 |
| TAU=0.8 | 0.886 | 0.816 | 0.849 | 0.658 | 0.000 |
| DELTA=0 | 0.886 | 0.816 | 0.849 | 0.711 | 0.000 |
| DELTA=1 | 0.886 | 0.816 | 0.849 | 0.711 | 0.000 |
| DELTA=2 (chosen) | 0.886 | 0.816 | 0.849 | 0.684 | 0.000 |
| DELTA=4 | 0.886 | 0.816 | 0.849 | 0.632 | 0.000 |
| ALPHA=0.8 | 0.895 | 0.895 | 0.895 | 0.711 | 0.000 |
| ALPHA=0.95 (chosen) | 0.886 | 0.816 | 0.849 | 0.684 | 0.000 |
| ALPHA=0.99 | 0.882 | 0.789 | 0.833 | 0.632 | 0.000 |

### Task B - Hindi/Hinglish set (25 sentences)

| System | Precision | Recall | F1 | Correction acc. | False corr. rate | Exact sentences |
|---|---|---|---|---|---|---|
| Baseline | 0.052 | 0.600 | 0.095 | 0.600 | 0.386 | 6/25 |
| Task A checker (before) | 0.050 | 0.600 | 0.092 | 0.600 | 0.150 | 11/25 |
| With Hindi enhancement (after) | 0.833 | 1.000 | 0.909 | 1.000 | 0.007 | 24/25 |

| Category | Before exact | After exact |
|---|---|---|
| hindi | 3/5 | 5/5 |
| code-mixed | 1/6 | 6/6 |
| transliteration | 2/5 | 4/5 |
| ambiguous | 3/5 | 5/5 |
| correct | 2/4 | 4/4 |

### Regression check on English set

| System | Precision | Recall | F1 | Correction acc. | False corr. rate | Exact sentences |
|---|---|---|---|---|---|---|
| Proposed, multilingual off | 0.886 | 0.816 | 0.849 | 0.684 | 0.000 | 27/38 |
| Proposed, multilingual on | 0.882 | 0.789 | 0.833 | 0.658 | 0.000 | 26/38 |

### Sentences not fully correct

- [EN proposed] #6 (non-word): `Please wirte your name on the form.` -> `Please with your name on the form.` (expected `Please write your name on the form.`)
- [EN proposed] #8 (real-word): `I would like to buy a peace of cake.` -> `I would like to buy a peace of cake.` (expected `I would like to buy a piece of cake.`)
- [EN proposed] #9 (real-word): `She is taller then her brother.` -> `She is taller then her brother.` (expected `She is taller than her brother.`)
- [EN proposed] #12 (real-word): `Please except my apology for the delay.` -> `Please except my apology for the delay.` (expected `Please accept my apology for the delay.`)
- [EN proposed] #15 (multiple): `Teh studnets were late for there exam.` -> `The students were late for there exam.` (expected `The students were late for their exam.`)
- [EN proposed] #16 (multiple): `I beleive the wether will be fine tomorow.` -> `I believe the wether will be fine tomorrow.` (expected `I believe the weather will be fine tomorrow.`)
- [EN proposed] #17 (multiple): `My freind sent me an emial last nite.` -> `My friend sent me an equal last time.` (expected `My friend sent me an email last night.`)
- [EN proposed] #18 (multiple): `The comittee will discus the budjet on Friday.` -> `The committee will discus the budget on Friday.` (expected `The committee will discuss the budget on Friday.`)
- [EN proposed] #19 (multiple): `She definately wants to go their again.` -> `She definitely wants to go their again.` (expected `She definitely wants to go there again.`)
- [EN proposed] #20 (multiple): `Its importent to recieve feedback early.` -> `Its important to receive feedback early.` (expected `It's important to receive feedback early.`)
- [EN proposed] #29 (ambiguous): `Please send me the fle by evening.` -> `Please send me the fle by evening.` (expected `Please send me the file by evening.`)
- [HI before] #4 (hindi): `मेरा घर बहूत दूर है।` -> `मेरा घर बहूत दूर है।` (expected `मेरा घर बहुत दूर है।`)
- [HI before] #5 (hindi): `हम कल बाजर जाएंगे।` -> `हम कल बाजर जाएंगे।` (expected `हम कल बाजार जाएंगे।`)
- [HI before] #6 (code-mixed): `Kal meeting hai, please time pe aana.` -> `Kal meeting had, please time he can.` (expected `Kal meeting hai, please time pe aana.`)
- [HI before] #7 (code-mixed): `Mera laptop slow hai, kya karu?` -> `Mera laptop slow hai, kay karu?` (expected `Mera laptop slow hai, kya karu?`)
- [HI before] #8 (code-mixed): `Yaar ye movie bahut acchi thi.` -> `Year ye movie bahut acchi the.` (expected `Yaar ye movie bahut acchi thi.`)
- [HI before] #9 (code-mixed): `Kal ki meeting cancel ho gayi, plese inform the team.` -> `Kal i meeting cancel ho gayi, please inform the team.` (expected `Kal ki meeting cancel ho gayi, please inform the team.`)
- [HI before] #11 (code-mixed): `Aaj ki meating cancel hai.` -> `As i meeting cancel hai.` (expected `Aaj ki meeting cancel hai.`)
- [HI before] #12 (transliteration): `Bohot accha kaam kiya tumne.` -> `But accha kaam kiya time.` (expected `Bohot accha kaam kiya tumne.`)
- [HI before] #13 (transliteration): `Nahin yaar, abhi nhi ho payega.` -> `Nahin year, api now ho payega.` (expected `Nahin yaar, abhi nhi ho payega.`)
- [HI before] #16 (transliteration): `Achha theek hai, kal milte hain.` -> `Alpha theek hai, kal milte hain.` (expected `Achha theek hai, kal milte hain.`)
- [HI before] #20 (ambiguous): `Is baat ka koi matlab nahi hai.` -> `Is that ka koi atlas nahi hai.` (expected `Is baat ka koi matlab nahi hai.`)
- [HI before] #21 (ambiguous): `Mujhe ek pen do.` -> `Much ek pen do.` (expected `Mujhe ek pen do.`)
- [HI before] #24 (correct): `Customer ne kaha ki product accha hai.` -> `Customer ne kaha i product accha hai.` (expected `Customer ne kaha ki product accha hai.`)
- [HI before] #25 (correct): `Shukriya, aapki madad se kaam ho gaya.` -> `Shukriya, api made se kaam ho gaya.` (expected `Shukriya, aapki madad se kaam ho gaya.`)
- [HI after] #15 (transliteration): `मैने जरूर भेजा था।` -> `मैंने जरूर भेजा था।` (expected `मैने जरूर भेजा था।`)

### LanguageTool (public API) on common subset

| id | input | LanguageTool suggestions |
|---|---|---|
| 4 | मेरा घर बहूत दूर है। | [NoopLanguage] no change |
| 5 | हम कल बाजर जाएंगे। | [NoopLanguage] no change |
| 9 | Kal ki meeting cancel ho gayi, plese inform the team. | [English (US)] Kal -> KAL/Key/Karl; ki -> Ki/I/km; gayi -> gays/Gaye/gay; plese -> please/Plesk |
| 10 | Payment ho gaya hai but recipt nahi mila. | [Tagalog] Payment -> Pasyente/Apartment/Amen; ho -> po/oo/to; hai -> hari/hain/hal; but -> buo/buto/bus; recipt -> Ecija/Egipto/Ehipto; nahi -> lahi/nagi/na hi; mila -> mula/sila/nila |
| 12 | Bohot accha kaam kiya tumne. | [English (US)] Bohot -> Boot/Bohol/Bo hot; accha -> Accra/acc ha; kaam -> Kama/AAM/ka am; kiya -> KIA/Kira/Kaya; tumne -> tune |
| 17 | Main bahut khush hoon. | [Tagalog] Main -> Man/Hain/Kain; bahut -> balut; khush -> krus/kusa; hoon -> doon/noon/roon |
| 19 | Wo log kal aaye the. | [English (US)] Wo -> WO/To/We; kal -> KAL/key/Karl; aaye -> Faye/Gaye/Kaye; the. -> ? |
| 20 | Is baat ka koi matlab nahi hai. | [Tagalog] Is -> Isa/IG/JS; baat -> bawat/bata/balat; koi -> kai/ko; matlab -> MATLAB/maalab/mataas; nahi -> lahi/nagi/na hi; hai -> hari/hain/hal |
