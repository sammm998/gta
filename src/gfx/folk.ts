/** Vilka figurer som finns. Samma lista används på gatan, i hotellen och i verktygen. */
export const FOLK = ['m4', 'w4', 'm6', 'w6', 'm8', 'w1', 'm3', 'w2', 'm2', 'w5', 'm1', 'w8', 'm9', 'w9', 'm10', 'w10', 'm11', 'w11', 'm12'];  // 19 stycken: då ger (i * 5) och (i * 7) alla sorter
/** Klädda för sitt jobb: croupierer, städning, poliser, vakter och berättelsens folk. */
export const STAFF = new Set(['m5', 'm7', 'v1', 'v2', 'rosa', 'w3', 'w7', 'cop', 'copf', 'cole', 'cole_bar', 'cole_jacket', 'cole_tee', 'cole_suit', 'cole_sport']);
/** Har ljust hår i bilden som färgas per person. De andra har sin egen hårfärg. */
export const TINT = new Set(['m1', 'm4', 'm5', 'w1', 'w4', 'w5']);
/** Kostym i egen färg som inte får färgas om. */
export const SUIT = new Set(['m12']);
/** Har redan något på huvudet eller framför ögonen. */
export const HAT = new Set(['m4', 'm6', 'm7', 'm9', 'm10', 'w6', 'w11']); export const SPECS = new Set(['m1', 'w4', 'w9']);
