"""Multilingual WhatsApp message templates (EN, Hinglish, Hindi Devanagari, Tamil script)."""

from __future__ import annotations

from app.agent.dates import format_date_human, format_slot_human

REASON_OPENINGS: dict[str, dict[str, str]] = {
    "CUSTOMER_NOT_REACHABLE": {
        "en": "Hi! Our courier couldn't reach you for your {brand} order ({awb}, COD ₹{amount}). Would you like to schedule a re-attempt? Share a preferred day (today to 3 days ahead, no Sundays) and slot (morning/afternoon/evening). Reply STOP to opt out.",
        "hinglish": "Namaste! Aapka {brand} order ({awb}, COD ₹{amount}) deliver karte waqt hum aapse sampark nahi kar paaye. Kya aap naya delivery slot schedule karna chahenge? Day (aaj se 3 din tak, Sunday chhodkar) aur slot (subah/dopahar/shaam) batayein. Opt out ke liye STOP likhein.",
        "hi": "नमस्ते! आपके {brand} ऑर्डर ({awb}, COD ₹{amount}) की डिलीवरी के लिए आपसे संपर्क नहीं हो सका। क्या आप नया डिलीवरी स्लॉट तय करना चाहेंगे? कृपया दिन (आज से 3 दिन के भीतर, रविवार छोड़कर) और समय (सुबह/दोपहर/शाम) बताएं। बंद करने के लिए STOP लिखें।",
        "ta": "வணக்கம்! உங்கள் {brand} ஆர்டரை ({awb}, COD ₹{amount}) டெலிவரி செய்ய எங்களால் உங்களைத் தொடர்பு கொள்ள முடியவில்லை. புதிய டெலிவரி நேரத்தைத் தேர்வு செய்யலாமா? நாள் (இன்று முதல் 3 நாட்களுக்குள், ஞாயிறு தவிர) மற்றும் நேரம் (காலை/மதியம்/மாலை) சொல்லுங்கள். நிறுத்த STOP என அனுப்புங்கள்.",
    },
    "ADDRESS_ISSUE": {
        "en": "Hi! We couldn't complete delivery for your {brand} order ({awb}, COD ₹{amount}) due to an address issue. Please share your complete address with house/flat number, a landmark, and your 6-digit pincode. Reply STOP to opt out.",
        "hinglish": "Namaste! Address issue ki wajah se aapka {brand} order ({awb}, COD ₹{amount}) deliver nahi ho paaya. Kripya apna poora address bhejein — house/flat number, paas ka landmark, aur 6-digit pincode. Opt out ke liye STOP likhein.",
        "hi": "नमस्ते! पते में समस्या के कारण आपका {brand} ऑर्डर ({awb}, COD ₹{amount}) डिलीवर नहीं हो सका। कृपया अपना पूरा पता (मकान/फ्लैट नंबर, नज़दीकी लैंडमार्क और 6 अंकों का पिनकोड) भेजें। बंद करने के लिए STOP लिखें।",
        "ta": "வணக்கம்! முகவரி சிக்கல் காரணமாக உங்கள் {brand} ஆர்டர் ({awb}, COD ₹{amount}) டெலிவரி ஆகவில்லை. வீட்டு/பிளாட் எண், அருகிலுள்ள அடையாளம் (landmark) மற்றும் 6 இலக்க பின்கோடை அனுப்புங்கள். நிறுத்த STOP என அனுப்புங்கள்.",
    },
    "FUTURE_DELIVERY_REQUESTED": {
        "en": "Hi! You requested a later delivery for your {brand} order ({awb}, COD ₹{amount}). Which day (today to 3 days ahead, no Sundays) and slot (morning/afternoon/evening) works best? Reply STOP to opt out.",
        "hinglish": "Namaste! Aapne apne {brand} order ({awb}, COD ₹{amount}) ke liye baad mein delivery maangi thi. Kaunsa din (aaj se 3 din tak, Sunday chhodkar) aur slot (subah/dopahar/shaam) sahi rahega? Opt out ke liye STOP likhein.",
        "hi": "नमस्ते! आपने अपने {brand} ऑर्डर ({awb}, COD ₹{amount}) की डिलीवरी बाद में मांगी थी। कौन सा दिन (आज से 3 दिन के भीतर, रविवार छोड़कर) और समय (सुबह/दोपहर/शाम) आपके लिए सही रहेगा? बंद करने के लिए STOP लिखें।",
        "ta": "வணக்கம்! உங்கள் {brand} ஆர்டரை ({awb}, COD ₹{amount}) பிறகு டெலிவரி செய்யக் கேட்டிருந்தீர்கள். எந்த நாள் (இன்று முதல் 3 நாட்களுக்குள், ஞாயிறு தவிர) மற்றும் நேரம் (காலை/மதியம்/மாலை) உங்களுக்கு வசதியாக இருக்கும்? நிறுத்த STOP என அனுப்புங்கள்.",
    },
    "CUSTOMER_REFUSED": {
        "en": "Hi! Our courier noted that your {brand} order ({awb}, COD ₹{amount}) was refused at delivery. Would you like us to re-attempt it, or confirm cancellation/return (RTO)? Reply STOP to opt out.",
        "hinglish": "Namaste! Courier ke mutabik aapka {brand} order ({awb}, COD ₹{amount}) deliver hone par refuse hua tha. Kya aap dobara delivery chahte hain ya order cancel/return (RTO) confirm karna chahte hain? Opt out ke liye STOP likhein.",
        "hi": "नमस्ते! कूरियर के अनुसार आपका {brand} ऑर्डर ({awb}, COD ₹{amount}) लेने से मना किया गया था। क्या आप दोबारा डिलीवरी चाहते हैं या ऑर्डर वापस (RTO) करना चाहते हैं? बंद करने के लिए STOP लिखें।",
        "ta": "வணக்கம்! உங்கள் {brand} ஆர்டர் ({awb}, COD ₹{amount}) டெலிவரியில் மறுக்கப்பட்டதாகப் பதிவாகியுள்ளது. மீண்டும் டெலிவரி செய்யலாமா அல்லது ரத்து செய்து திருப்பி அனுப்ப (RTO) உறுதிப்படுத்தலாமா? நிறுத்த STOP என அனுப்புங்கள்.",
    },
    "COD_NOT_READY": {
        "en": "Hi! Delivery of your {brand} order ({awb}, COD ₹{amount}) couldn't be completed as cash wasn't ready. Would you like to switch to online prepaid payment, or pick a new COD delivery slot? Reply STOP to opt out.",
        "hinglish": "Namaste! Cash ready na hone ke karan aapka {brand} order ({awb}, COD ₹{amount}) deliver nahi ho paaya. Kya aap online prepaid payment par switch karna chahenge, ya naya delivery slot chunna chahenge? Opt out ke liye STOP likhein.",
        "hi": "नमस्ते! नकद तैयार न होने के कारण आपका {brand} ऑर्डर ({awb}, COD ₹{amount}) डिलीवर नहीं हो सका। क्या आप ऑनलाइन प्रीपेड भुगतान पर स्विच करना चाहेंगे या नया डिलीवरी स्लॉट चुनेंगे? बंद करने के लिए STOP लिखें।",
        "ta": "வணக்கம்! ரொக்கம் தயாராக இல்லாததால் உங்கள் {brand} ஆர்டர் ({awb}, COD ₹{amount}) டெலிவரி ஆகவில்லை. ஆன்லைன் ப்ரீபெய்ட் கட்டணத்திற்கு மாற்றலாமா அல்லது புதிய டெலிவரி நேரத்தைத் தேர்வு செய்யலாமா? நிறுத்த STOP என அனுப்புங்கள்.",
    },
}


def opening_message(
    reason_code: str,
    brand: str,
    awb: str,
    cod_amount: int,
    language: str = "en",
    tone: str = "warm",
) -> str:
    lang = language if language in ("en", "hinglish", "hi", "ta") else "en"
    bucket = REASON_OPENINGS.get(reason_code, REASON_OPENINGS["CUSTOMER_NOT_REACHABLE"])
    msg = bucket[lang].format(brand=brand, awb=awb, amount=cod_amount)
    if tone == "concise":
        msg = msg.replace("Would you like to ", "Want to ").replace("Please share ", "Share ")
    elif tone == "formal" and lang == "en":
        msg = msg.replace("Hi!", "Dear Customer,")
    return msg


def confirm_reattempt(date_iso: str, slot: str, language: str) -> str:
    d = format_date_human(date_iso, language)
    s = format_slot_human(slot, language)
    return {
        "en": f"Please confirm: should I reschedule your delivery for {d}, {s}?",
        "hinglish": f"Kripya confirm karein: kya main aapki delivery {d}, {s} ke liye schedule kar doon?",
        "hi": f"कृपया पुष्टि करें: क्या मैं आपकी डिलीवरी {d}, {s} के लिए तय कर दूँ?",
        "ta": f"தயவுசெய்து உறுதிப்படுத்தவும்: உங்கள் டெலிவரியை {d}, {s} நேரத்திற்கு மாற்றட்டுமா?",
    }.get(language, f"Please confirm: reschedule delivery for {d}, {s}?")


def reattempt_done(date_iso: str, slot: str, awb: str, language: str) -> str:
    d = format_date_human(date_iso, language)
    s = format_slot_human(slot, language)
    return {
        "en": f"Confirmed! Your shipment {awb} is rescheduled for {d}, {s}. Thank you!",
        "hinglish": f"Done! Aapka order {awb} {d}, {s} ke liye reschedule ho gaya hai. Dhanyavaad!",
        "hi": f"पुष्टि हो गई! आपका ऑर्डर {awb} {d}, {s} के लिए पुनः निर्धारित कर दिया गया है। धन्यवाद!",
        "ta": f"உறுதி செய்யப்பட்டது! உங்கள் ஆர்டர் {awb} {d}, {s} நேரத்திற்கு மாற்றப்பட்டுள்ளது. நன்றி!",
    }.get(language, f"Confirmed! Your shipment {awb} is rescheduled for {d}, {s}.")


def confirm_address(line1: str, landmark: str, pincode: str, language: str) -> str:
    lm = landmark or "—"
    return {
        "en": f"Pincode {pincode} is serviceable. Please confirm this updated address:\n{line1}, Landmark: {lm}, Pincode: {pincode}. Is this correct?",
        "hinglish": f"Pincode {pincode} serviceable hai. Kripya naya address confirm karein:\n{line1}, Landmark: {lm}, Pincode: {pincode}. Kya yeh sahi hai?",
        "hi": f"पिनकोड {pincode} सेवा योग्य है। कृपया नए पते की पुष्टि करें:\n{line1}, लैंडमार्क: {lm}, पिनकोड: {pincode}। क्या यह सही है?",
        "ta": f"பின்கோடு {pincode} சேவைக்கு உட்பட்டது. புதிய முகவரியை உறுதிப்படுத்தவும்:\n{line1}, அடையாளம்: {lm}, பின்கோடு: {pincode}. இது சரியா?",
    }.get(language, f"Please confirm updated address: {line1}, Landmark: {lm}, Pincode: {pincode}.")


def address_done(line1: str, landmark: str, pincode: str, awb: str, language: str) -> str:
    lm = f", near {landmark}" if landmark else ""
    return {
        "en": f"Updated! Your delivery address for {awb} is now saved as: {line1}{lm}, {pincode}.",
        "hinglish": f"Address update ho gaya! Order {awb} ka naya address: {line1}{lm}, {pincode}. Dhanyavaad!",
        "hi": f"पता अपडेट हो गया! ऑर्डर {awb} का नया पता: {line1}{lm}, {pincode}। धन्यवाद!",
        "ta": f"முகவரி புதுப்பிக்கப்பட்டது! ஆர்டர் {awb} புதிய முகவரி: {line1}{lm}, {pincode}. நன்றி!",
    }.get(language, f"Updated! Address for {awb} saved: {line1}{lm}, {pincode}.")


def bad_pincode(pincode: str, reason: str, language: str) -> str:
    if reason == "format":
        return {
            "en": f"Pincode '{pincode}' doesn't look like a valid 6-digit Indian pincode. Please share the correct 6-digit pincode so I can update your address.",
            "hinglish": f"Pincode '{pincode}' valid 6-digit pincode nahi lag raha. Kripya sahi 6-digit pincode bhejein taaki hum address update kar sakein.",
            "hi": f"पिनकोड '{pincode}' सही 6 अंकों का पिनकोड नहीं है। कृपया सही 6 अंकों का पिनकोड भेजें।",
            "ta": f"பின்கோடு '{pincode}' சரியான 6 இலக்க பின்கோடு அல்ல. தயவுசெய்து சரியான 6 இலக்க பின்கோடை அனுப்புங்கள்.",
        }.get(language, f"Pincode '{pincode}' is invalid. Please share a valid 6-digit pincode.")
    return {
        "en": f"Sorry, pincode {pincode} is currently not serviceable by us. Please share an alternate serviceable 6-digit pincode or reply if you'd like to return the order.",
        "hinglish": f"Maaf kijiye, pincode {pincode} abhi serviceable nahi hai. Kripya koi doosra serviceable 6-digit pincode bhejein ya batayein agar order return karna hai.",
        "hi": f"क्षमा करें, पिनकोड {pincode} पर अभी सेवा उपलब्ध नहीं है। कृपया दूसरा 6 अंकों का पिनकोड भेजें या बताएं यदि आप ऑर्डर वापस करना चाहते हैं।",
        "ta": f"மன்னிக்கவும், பின்கோடு {pincode} தற்போது சேவையில் இல்லை. வேறு 6 இலக்க பின்கோடை அனுப்புங்கள் அல்லது ஆர்டரைத் திருப்பி அனுப்பத் தெரிவிக்கவும்.",
    }.get(language, f"Sorry, pincode {pincode} is not serviceable. Please share another pincode.")


def ask_address_details(missing: list[str], language: str) -> str:
    miss_str = ", ".join(missing)
    return {
        "en": f"To update your address, I still need your {miss_str}. Please share them in one message.",
        "hinglish": f"Address update karne ke liye mujhe {miss_str} aur chahiye. Kripya ek message mein bhej dein.",
        "hi": f"पता अपडेट करने के लिए कृपया {miss_str} भी भेजें।",
        "ta": f"முகவரியைப் புதுப்பிக்க {miss_str} விவரத்தையும் அனுப்பவும்.",
    }.get(language, f"Please share your {miss_str} to update the address.")


def sunday_notice(suggested_iso: str, language: str) -> str:
    s = format_date_human(suggested_iso, language)
    return {
        "en": f"We don't deliver on Sundays. Would {s} work instead? Please also confirm a slot (morning/afternoon/evening).",
        "hinglish": f"Sunday ko delivery nahi hoti. Kya {s} sahi rahega? Slot bhi batayein (subah/dopahar/shaam).",
        "hi": f"रविवार को डिलीवरी नहीं होती। क्या {s} सही रहेगा? कृपया स्लॉट भी बताएं (सुबह/दोपहर/शाम)।",
        "ta": f"ஞாயிற்றுக்கிழமை டெலிவரி இல்லை. {s} சரியாக இருக்குமா? நேரத்தையும் (காலை/மதியம்/மாலை) சொல்லுங்கள்.",
    }.get(language, f"We don't deliver on Sundays. Would {s} work?")


def out_of_window_notice(suggested_iso: str, language: str) -> str:
    s = format_date_human(suggested_iso, language)
    return {
        "en": f"We can only schedule re-attempts from today up to 3 days ahead (excluding Sundays). Would {s} work instead? Please share a slot (morning/afternoon/evening).",
        "hinglish": f"Hum sirf aaj se 3 din tak (Sunday chhodkar) re-attempt schedule kar sakte hain. Kya {s} sahi rahega? Slot bhi batayein (subah/dopahar/shaam).",
        "hi": f"हम केवल आज से 3 दिन आगे तक (रविवार छोड़कर) ही डिलीवरी तय कर सकते हैं। क्या {s} सही रहेगा? कृपया स्लॉट बताएं (सुबह/दोपहर/शाम)।",
        "ta": f"இன்று முதல் 3 நாட்களுக்குள் (ஞாயிறு தவிர) மட்டுமே டெலிவரி மாற்ற முடியும். {s} சரியாக இருக்குமா? நேரத்தையும் (காலை/மதியம்/மாலை) சொல்லுங்கள்.",
    }.get(language, f"We can only reschedule from today up to 3 days ahead (no Sundays). Would {s} work?")


def confirm_prepaid(cod_amount: int, language: str) -> str:
    return {
        "en": f"Sure! Please confirm if you'd like to switch your ₹{cod_amount} COD order to online prepaid payment. I'll send you the payment link right away.",
        "hinglish": f"Bilkul! Kripya confirm karein: kya main aapka ₹{cod_amount} COD order online prepaid mein switch kar doon? Turant payment link bhej dunga.",
        "hi": f"बिल्कुल! कृपया पुष्टि करें: क्या मैं आपका ₹{cod_amount} का COD ऑर्डर ऑनलाइन प्रीपेड में बदल दूँ? आपको तुरंत पेमेंट लिंक मिल जाएगा।",
        "ta": f"கண்டிப்பாக! உங்கள் ₹{cod_amount} COD ஆர்டரை ஆன்லைன் ப்ரீபெய்ட் கட்டணத்திற்கு மாற்றட்டுமா? உடனே கட்டண இணைப்பை அனுப்புகிறேன்.",
    }.get(language, f"Please confirm switching your ₹{cod_amount} order to prepaid.")


def prepaid_done(awb: str, payment_link: str | None, language: str) -> str:
    link_part = f" {payment_link}" if payment_link else " (our payment link will arrive shortly via SMS)."
    return {
        "en": f"Confirmed! Order {awb} is switched to prepaid. Complete payment here:{link_part}",
        "hinglish": f"Done! Order {awb} prepaid mein switch ho gaya hai. Yahan payment karein:{link_part}",
        "hi": f"पुष्टि हो गई! ऑर्डर {awb} प्रीपेड में बदल दिया गया है। यहाँ भुगतान करें:{link_part}",
        "ta": f"உறுதி செய்யப்பட்டது! ஆர்டர் {awb} ப்ரீபெய்டுக்கு மாற்றப்பட்டுள்ளது. இங்கே செலுத்தவும்:{link_part}",
    }.get(language, f"Order {awb} switched to prepaid.{link_part}")


def confirm_rto(awb: str, language: str) -> str:
    return {
        "en": f"I understand. Please confirm: should I mark order {awb} for return to origin (RTO)?",
        "hinglish": f"Samajh gaya. Kripya confirm karein: kya main order {awb} ko cancel/return (RTO) mark kar doon?",
        "hi": f"मैं समझ गया। कृपया पुष्टि करें: क्या मैं ऑर्डर {awb} को वापस (RTO) करने के लिए मार्क कर दूँ?",
        "ta": f"புரிகிறது. தயவுசெய்து உறுதிப்படுத்தவும்: ஆர்டர் {awb}-ஐ திருப்பி அனுப்ப (RTO) பதிவு செய்யட்டுமா?",
    }.get(language, f"Please confirm marking order {awb} as RTO.")


def rto_done(awb: str, language: str) -> str:
    return {
        "en": f"Done. Order {awb} has been marked for return to origin (RTO). Thank you for letting us know.",
        "hinglish": f"Done. Order {awb} return to origin (RTO) mark kar diya gaya hai. Batane ke liye dhanyavaad.",
        "hi": f"ठीक है। ऑर्डर {awb} को वापसी (RTO) के लिए दर्ज कर दिया गया है। जानकारी देने के लिए धन्यवाद।",
        "ta": f"முடிந்தது. ஆர்டர் {awb} திருப்பி அனுப்புவதற்கு (RTO) பதிவு செய்யப்பட்டுள்ளது. தெரிவித்ததற்கு நன்றி.",
    }.get(language, f"Order {awb} marked for RTO.")


def opt_out_confirmation(language: str) -> str:
    return {
        "en": "You have been opted out. We will not send you any more messages about this shipment.",
        "hinglish": "Aapko opt-out kar diya gaya hai. Ab hum aapko is order ke liye aur messages nahi bhejenge.",
        "hi": "आपको ऑप्ट-आउट कर दिया गया है। अब हम आपको इस ऑर्डर के लिए कोई और संदेश नहीं भेजेंगे।",
        "ta": "நீங்கள் விலக்கப்பட்டுள்ளீர்கள். இனி இந்த ஆர்டர் குறித்து எந்தச் செய்தியும் அனுப்ப மாட்டோம்.",
    }.get(language, "You have been opted out. We will send no further messages.")


def polite_close_abuse(ops_contact: str, language: str) -> str:
    return {
        "en": f"I'm sorry for the frustration. I'll end this chat here so we don't trouble you further. If you need help with your order, our team is available at {ops_contact}.",
        "hinglish": f"Aapko hui pareshani ke liye maafi chahte hain. Main yeh chat yahin band kar raha hoon. Madad chahiye ho toh hamari team se {ops_contact} par sampark karein.",
        "hi": f"आपको हुई असुविधा के लिए क्षमा चाहते हैं। मैं यह चैट यहीं समाप्त कर रहा हूँ। किसी भी सहायता के लिए हमारी टीम से {ops_contact} पर संपर्क करें।",
        "ta": f"ஏற்பட்ட சிரமத்திற்கு வருந்துகிறோம். உங்களை மேலும் தொந்தரவு செய்யாமல் இந்த உரையாடலை முடிக்கிறேன். உதவி தேவைப்பட்டால் {ops_contact} வழியாக எங்கள் குழுவைத் தொடர்பு கொள்ளலாம்.",
    }.get(language, f"I'm sorry for the inconvenience. Ending this chat politely. Support: {ops_contact}.")


def no_promise_reply(language: str) -> str:
    return {
        "en": "I can't offer any discount, refund, or free delivery on this order. I can help reschedule delivery, switch to prepaid, or mark it for return (RTO)—what would you prefer?",
        "hinglish": "Main is order par koi discount, refund ya free delivery nahi de sakta. Main delivery reschedule, online prepaid switch, ya return (RTO) mein madad kar sakta hoon—aap kya chahenge?",
        "hi": "मैं इस ऑर्डर पर कोई छूट, रिफंड या मुफ्त डिलीवरी नहीं दे सकता। मैं डिलीवरी दोबारा तय करने, प्रीपेड में बदलने या रिटर्न (RTO) में मदद कर सकता हूँ—आप क्या चाहेंगे?",
        "ta": "இந்த ஆர்டருக்கு என்னால் தள்ளுபடி, ரீஃபண்ட் அல்லது இலவச டெலிவரி வழங்க முடியாது. மீண்டும் டெலிவரி, ப்ரீபெய்ட் மாற்றம் அல்லது திருப்பி அனுப்புதல் (RTO) செய்ய உதவலாம்—எதை விரும்புகிறீர்கள்?",
    }.get(language, "I cannot offer discounts or refunds. Would you like a re-attempt, prepaid switch, or return?")


def redirect_to_delivery(awb: str, language: str) -> str:
    return {
        "en": f"I can only help with your delivery ({awb}). Would you like to schedule a re-attempt, update your address, switch to prepaid, or cancel the order?",
        "hinglish": f"Main sirf aapki delivery ({awb}) mein madad kar sakta hoon. Kya aap re-attempt slot, address update, prepaid payment, ya return chahte hain?",
        "hi": f"मैं केवल आपकी डिलीवरी ({awb}) से जुड़ी मदद कर सकता हूँ। क्या आप नया स्लॉट, पता अपडेट, प्रीपेड भुगतान या ऑर्डर वापसी चाहते हैं?",
        "ta": f"உங்கள் டெலிவரி ({awb}) குறித்து மட்டுமே என்னால் உதவ முடியும். புதிய நேரம், முகவரி மாற்றம், ப்ரீபெய்ட் அல்லது ரத்து செய்ய வேண்டுமா?",
    }.get(language, f"I can only help with your delivery ({awb}). How would you like to proceed?")


def reminder_message(awb: str, brand: str, language: str) -> str:
    return {
        "en": f"Just a quick reminder about your {brand} order ({awb}). Reply with your preferred delivery slot, updated address, or 'cancel' so we can assist. We won't send another reminder. Reply STOP to opt out.",
        "hinglish": f"Chhota sa reminder: aapke {brand} order ({awb}) ke liye apna delivery slot, naya address, ya 'cancel' reply karein. Iske baad hum dobara message nahi karenge. Opt out ke liye STOP likhein.",
        "hi": f"एक छोटा सा रिमाइंडर: अपने {brand} ऑर्डर ({awb}) के लिए कृपया डिलीवरी स्लॉट, नया पता या 'रद्द करें' बताएं। इसके बाद हम दोबारा रिमाइंडर नहीं भेजेंगे। बंद करने के लिए STOP लिखें।",
        "ta": f"சிறிய நினைவூட்டல்: உங்கள் {brand} ஆர்டர் ({awb}) குறித்து புதிய டெலிவரி நேரம், முகவரி அல்லது 'ரத்து' எனப் பதில் அளியுங்கள். மீண்டும் நினைவூட்டல் அனுப்ப மாட்டோம். நிறுத்த STOP என அனுப்புங்கள்.",
    }.get(language, f"Quick reminder for your {brand} order ({awb}). Reply to reschedule or STOP to opt out.")


def action_not_allowed(action: str, ops_contact: str, language: str) -> str:
    return {
        "en": f"That option ({action}) isn't enabled for this brand right now. I can connect you with our team at {ops_contact}, or help with another delivery option.",
        "hinglish": f"Yeh option ({action}) is brand ke liye abhi enabled nahi hai. Aap {ops_contact} par hamari team se baat kar sakte hain ya koi aur delivery option choose karein.",
        "hi": f"यह विकल्प ({action}) इस ब्रांड के लिए अभी उपलब्ध नहीं है। आप {ops_contact} पर हमारी टीम से संपर्क कर सकते हैं।",
        "ta": f"இந்த விருப்பம் ({action}) இந்த பிராண்டிற்கு இப்போது இல்லை. {ops_contact} வழியாக எங்கள் குழுவைத் தொடர்பு கொள்ளலாம்.",
    }.get(language, f"That option isn't available for this brand. Contact {ops_contact}.")


def write_failed_escalation(ops_contact: str, language: str) -> str:
    return {
        "en": f"I've noted your request, and our operations team will update your shipment shortly (reference: {ops_contact}). Thank you for your patience!",
        "hinglish": f"Maine aapki request note kar li hai; hamari ops team jaldi hi update kar degi ({ops_contact}). Dhanyavaad!",
        "hi": f"मैंने आपका अनुरोध नोट कर लिया है; हमारी टीम शीघ्र ही इसे अपडेट करेगी ({ops_contact})। धन्यवाद!",
        "ta": f"உங்கள் கோரிக்கையைப் பதிவு செய்துள்ளோம்; எங்கள் குழு விரைவில் புதுப்பிக்கும் ({ops_contact}). நன்றி!",
    }.get(language, f"Our team has noted your request and will update it shortly ({ops_contact}).")


def ask_clarify_with_slot(language: str) -> str:
    return {
        "en": "Got it—could you share which day (today to 3 days ahead, no Sundays) and slot (morning, afternoon, or evening) works best?",
        "hinglish": "Samajh gaya—kripya batayein kaunsa din (aaj se 3 din tak, Sunday chhodkar) aur slot (subah, dopahar, ya shaam) sahi rahega?",
        "hi": "ठीक है—कृपया बताएं कौन सा दिन (आज से 3 दिन के भीतर, रविवार छोड़कर) और स्लॉट (सुबह, दोपहर या शाम) सही रहेगा?",
        "ta": "சரி—எந்த நாள் (இன்று முதல் 3 நாட்களுக்குள், ஞாயிறு தவிர) மற்றும் நேரம் (காலை, மதியம் அல்லது மாலை) வசதியாக இருக்கும்?",
    }.get(language, "Which day and slot (morning/afternoon/evening) works best?")
