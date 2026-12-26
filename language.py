import re

LANG = ["en", "hinglish", "hi", "ta"]


def detect(t, old):
    if t.lower() in LANG:
        return t.lower()
    if re.search("[அ-௿]", t):
        return "ta"
    if re.search("[ऀ-ॿ]", t):
        return "hi"
    if re.search(
        r"\b(kal|parso|hai|karo|chahiye|nahi|shaam|subah|galat|bhej|bhai|haan|paas|kya|do toh|yaar|jeeta|batao|bekaar)\b",
        t,
        re.I,
    ):
        return "hinglish"
    if len(t.split()) > 2 and t.isascii():
        return "en"
    return old


BOOK = {}
for row in """late|We couldn’t complete your delivery. Which day and time work for you?|Delivery nahi ho paayi. Kaunsa din aur time theek rahega?|डिलीवरी नहीं हो पाई। कौन सा दिन और समय ठीक रहेगा?|டெலிவரி செய்ய முடியவில்லை. எந்த நாள், நேரம் வசதியாக இருக்கும்?
future|You asked for a later delivery. Which day and slot work best?|Baad mein delivery ke liye kaunsa din aur time theek hai?|बाद में डिलीवरी के लिए दिन और समय चुनें।|பின்னர் டெலிவரி செய்ய நாள் மற்றும் நேரம் சொல்லுங்கள்.
addr|We had trouble finding you. Please share the house number, street, landmark and six-digit pincode.|Ghar number, gali, landmark aur 6 digit pincode batayein.|घर नंबर, गली, लैंडमार्क और छह अंकों का पिनकोड बताएं।|வீட்டு எண், தெரு, அருகிலுள்ள அடையாளம் மற்றும் ஆறு இலக்க பின்கோடு சொல்லுங்கள்.
land|What nearby landmark would help the courier?|Paas ka landmark batayein.|पास का लैंडमार्क बताएं।|அருகிலுள்ள அடையாளம் என்ன?
pin|Please check the six-digit pincode. We need a serviceable one.|Serviceable 6 digit pincode dobara batayein.|सेवा उपलब्ध होने वाला छह अंकों का पिनकोड बताएं।|சேவை உள்ள ஆறு இலக்க பின்கோடை சரிபார்க்கவும்.
cod|Would you prefer online payment or another attempt with cash on delivery?|Online pay karna hai ya COD ke saath doosra time chahiye?|ऑनलाइन भुगतान या नकद के साथ दूसरी डिलीवरी चाहेंगे?|ஆன்லைன் கட்டணமா அல்லது வேறு நேரத்தில் பணம் கொடுத்து பெற வேண்டுமா?
upi|Pay online now or asking about doorstep UPI? Doorstep UPI is unverified.|Abhi online ya delivery par UPI? Doorstep UPI confirm nahi hai.|अभी ऑनलाइन या डिलीवरी पर UPI? डिलीवरी पर UPI की पुष्टि नहीं है।|இப்போது ஆன்லைனா அல்லது டெலிவரியில் UPIயா? டெலிவரியில் UPI உறுதியில்லை.
want|Would you still like to receive this order?|Kya aapko ye order chahiye?|क्या आप यह ऑर्डर लेना चाहते हैं?|இந்த ஆர்டர் இன்னும் வேண்டுமா?
family|Would you like to check with family or return the shipment?|Family se check karenge ya return karein?|परिवार से पूछेंगे या पार्सल वापस भेजें?|குடும்பத்திடம் கேட்கிறீர்களா அல்லது திருப்பி அனுப்பவா?
review|Please confirm these changes or tell me what to edit.|Confirm karein ya badlav batayein.|पुष्टि करें या बदलाव बताएं।|உறுதிப்படுத்தவும் அல்லது மாற்றம் சொல்லுங்கள்.
rto|Return shipment to seller|Seller ko return|विक्रेता को वापस भेजें|விற்பனையாளருக்குத் திருப்பி அனுப்பவும்
prepaid|Switch to prepaid and request official payment link|Prepaid karke official payment link mangayein|प्रीपेड करें और आधिकारिक भुगतान लिंक मंगाएं|முன்பணம் செலுத்த அதிகாரப்பூர்வ கட்டண இணைப்பு கோரவும்
privacy|Never share OTPs, PINs or card details in chat.|OTP, PIN ya card details chat mein share na karein.|ओटीपी, पिन या कार्ड की जानकारी साझा न करें।|OTP, PIN அல்லது அட்டை தகவலை இங்கே பகிர வேண்டாம்.
verify|Please don’t pay again while we check the payment record.|Payment check hone tak dobara pay na karein.|भुगतान की जाँच होने तक दोबारा भुगतान न करें।|கட்டணம் சரிபார்க்கப்படும் வரை மீண்டும் பணம் செலுத்த வேண்டாம்.
handoff|I’ve flagged this for our support team to review.|Support team ko review ke liye bataya hai.|सहायता टीम को जाँच के लिए बताया है।|உதவி குழுவிடம் சரிபார்க்க அனுப்பியுள்ளேன்.
stop|You’re opted out. No more messages.|Ab messages nahi aayenge.|अब संदेश नहीं आएंगे।|இனி செய்திகள் வராது.
close|Sorry for the trouble. I’ll close this chat. Support is available from the menu.|Takleef ke liye maaf kijiye. Chat band kar raha hoon. Menu mein support hai.|असुविधा के लिए खेद है। चैट बंद कर रहे हैं। मेन्यू से मदद लें।|சிரமத்திற்கு மன்னிக்கவும். உரையாடலை முடிக்கிறேன். மெனுவில் உதவி பெறலாம்.
safe|I can’t offer discounts, refunds or free delivery. Would you prefer another attempt or a return?|Discount, refund ya free delivery nahi de sakta. Delivery dobara ya return?|छूट, रिफंड या मुफ्त डिलीवरी नहीं दे सकते। दोबारा डिलीवरी या वापसी?|தள்ளுபடி, பணத்திருப்பம் அல்லது இலவச டெலிவரி வழங்க முடியாது. மீண்டும் டெலிவரியா அல்லது திருப்பி அனுப்பவா?
redirect|I can help with your delivery. What would you like to change?|Delivery mein kya help chahiye?|डिलीवरी में क्या मदद चाहिए?|டெலிவரிக்கு என்ன உதவி வேண்டும்?
invalid|Choose a date from today through three days ahead, excluding Sundays.|Aaj se 3 din tak, Sunday chhod kar date chunein.|आज से तीन दिन के भीतर रविवार छोड़कर दिन चुनें।|இன்று முதல் மூன்று நாட்களுக்குள் ஞாயிறு தவிர தேர்ந்தெடுக்கவும்.
slot|Morning, afternoon or evening?|Subah, dopahar ya shaam?|सुबह, दोपहर या शाम?|காலை, மதியம் அல்லது மாலை?
day|Which delivery date?|Kaunsa din?|कौन सा दिन?|எந்த நாள்?
morning|Morning|Subah|सुबह|காலை
afternoon|Afternoon|Dopahar|दोपहर|மதியம்
evening|Evening|Shaam|शाम|மாலை
wait|I’ll wait. No new changes submitted.|Theek hai, koi naya change submit nahi hua.|ठीक है, कोई नया बदलाव नहीं भेजा।|சரி, புதிய மாற்றம் அனுப்பவில்லை.
remind|Still need delivery help? Reply here when ready.|Delivery mein help chahiye toh reply karein.|डिलीवरी के लिए मदद चाहिए तो जवाब दें।|டெலிவரி உதவி தேவைப்பட்டால் இங்கே பதிலளிக்கவும்.
done|Shipment update confirmed|Shipment update confirm ho gaya|शिपमेंट अपडेट की पुष्टि हुई|பார்சல் மாற்றம் உறுதியானது
uncertain|Update unverified. Please don’t resubmit.|Update verify nahi hua. Dobara submit na karein.|पुष्टि बाकी है। दोबारा न भेजें।|இன்னும் உறுதியாகவில்லை. மீண்டும் அனுப்ப வேண்டாம்.
dispute|Sorry about that. Your report is recorded. Would you like another attempt?|Maaf kijiye. Issue record hua. Dobara delivery chahiye?|खेद है। शिकायत दर्ज हुई। दोबारा डिलीवरी चाहिए?|மன்னிக்கவும். புகார் பதிவானது. மீண்டும் டெலிவரி வேண்டுமா?
instructions|I can request a call before arrival. Exact times aren’t guaranteed.|Call ki request kar sakta hoon. Exact time guarantee nahi hai.|कॉल का अनुरोध कर सकते हैं। सटीक समय तय नहीं है।|அழைக்க கோரலாம். சரியான நேரம் உறுதியில்லை.""".splitlines():
    k, *values = row.split("|")
    BOOK[k] = values


def tr(c, k):
    return BOOK[k][LANG.index(c["lang"])]
