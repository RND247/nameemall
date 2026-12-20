// Player names in Co-Op rooms are shown to everyone, including kids, so rude ones are replaced.
// An empty result means "no name": the game then shows "Player 3" in each player's own language.

export const NAME_MAX = 16;

// Anywhere in the name, also when spelled with digits or symbols
const ANYWHERE = ['fuck', 'fvck', 'shit', 'cunt', 'nigger', 'nigga', 'faggot', 'bitch', 'whore', 'porn', 'hitler', 'penis', 'vagina',
  'retard', 'pussy', 'asshole', 'mierda', 'cabron', 'gilipollas', 'putain', 'salope', 'connard', 'encule', 'scheisse', 'hurensohn',
  'fotze', 'arschloch', 'wichser', 'cazzo', 'stronzo', 'vaffanculo', 'troia',
  'זונה', 'שרמוטה', 'מניאק', 'כוסאמק', 'כוסעמק', 'היטלר',
  'ちんこ', 'まんこ', 'ちんぽ', '死ね', '씨발', '시발', '병신', '개새끼', '操你', '傻逼', '傻屄', '幹你', '鸡巴', '雞巴'];
// Only as a whole word: these are also parts of harmless names
const WORDS = ['dick', 'cock', 'rape', 'rapist', 'sex', 'nazi', 'kike', 'slut', 'cum', 'anus', 'tits', 'fag', 'puta', 'puto', 'polla', 'coño', 'cono',
  'merde', 'pute', 'bite', 'nique', 'ntm', 'ficken', 'nutte', 'merda', 'puttana', 'figa', 'זין', 'כוס'];

// Harmless names that contain one of the above
const FINE = /banshitrouye|scunthorpe/g;

const LOOKALIKE = { 0: 'o', 1: 'i', 3: 'e', 4: 'a', 5: 's', 7: 't', 8: 'b', '@': 'a', $: 's', '!': 'i', '|': 'i' };

export function cleanName(raw) {
  if (typeof raw !== 'string') return '';
  // Control, invisible and direction-changing characters, and stacks of accents, can break other players' lists
  const name = [...raw.normalize('NFC').replace(/[\p{C}\p{Zl}\p{Zp}]/gu, '').replace(/\p{M}{3,}/gu, '').replace(/\s+/g, ' ').trim()]
    .slice(0, NAME_MAX).join('').trim();
  return isRude(name) ? '' : name;
}

export function isRude(name) {
  const base = name.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').normalize('NFC');
  const plain = base.replace(/[013457 8@$!|]/g, c => LOOKALIKE[c] || c);
  const joined = plain.replace(/[^\p{L}]/gu, '').replace(FINE, '');
  const squeezed = joined.replace(/(.)\1+/gu, '$1');
  if (ANYWHERE.some(w => joined.includes(w) || squeezed.includes(w.replace(/(.)\1+/gu, '$1')))) return true;
  return [base, plain].some(s => s.split(/[^\p{L}]+/u).some(w => WORDS.includes(w))) || WORDS.includes(joined);
}
