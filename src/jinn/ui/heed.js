/* Has he said all of it? A pause in the middle of a thought is no order. (Saif, 30 Dec 2026: “in voice mode it must not begin
   to work before it has understood what we are talking about.”) */
(() => {
  "use strict";
  window.jinn = window.jinn || {};
  const last = (list) => new RegExp(`(?:^|[\\s,-])(?:${list})[\\s.!,…]*$`.normalize("NFC"), "i");
  // Words with which no sentence ends.
  const OPEN = last("আর|এবং|কিন্তু|তারপর|তারপরে|এরপর|যেন|যদি|মানে|ধরো|যেমন|নামে|নামের|মধ্যে|ভিতরে|ভেতরে|থেকে|জন্য|সাথে|দিয়ে|হলে|গিয়ে|আমার|তোমার|অথবা|নাকি|কারণ|যেটা|যেখানে|যখন|and|but|or|then|so|because|if|that|which|the|a|an|to|of|with|from|my|your|called|named|um|uh|uhm|maybe|also");
  // “ডাউনলোড ফোল্ডারের”, “ওই ফাইলটাকে”: something of it, or something with it, is still to come.
  const CASE = /[\u0980-\u09ff]{2,}(?:ের|টার|টাকে|গুলোকে|গুলোর|দেরকে)[\s.!,…]*$/;
  const VERB = /(?:^|\s)(?:করো|কর|করুন|দাও|দেন|বলো|বলেন|খোলো|চালাও|যাও|দেখাও|লেখো|আনো|রাখো|সরাও|আছে|নেই|নাই|হবে|চাই|open|close|show|play|tell|make|send|write|find|search|go|stop|start|turn|delete|save|click|type|read|run)(?=\s|$|[.,!?])/i;
  /** asked: Jinn has just asked him something, so one word can be the whole answer. */
  window.jinn.unfinished = (text, asked = false) => {
    const said = text.normalize("NFC").trim();
    if (!said || /[?？]\s*$/.test(said)) return false;
    if (/\b(?:turn|switch|log|carry|move|go|come|sign|zoom) (?:\S+ ){0,3}(?:on|off|in|out|up|down|to)[\s.!]*$/i.test(said)) return false;
    if (OPEN.test(said)) return !(asked && said.split(/\s+/).length < 3);
    return !asked && CASE.test(said) && !VERB.test(said) && said.split(/\s+/).length < 9;
  };
})();
