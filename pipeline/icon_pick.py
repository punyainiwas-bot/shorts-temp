"""Picks a picture (icon) for every scene from what the line is ABOUT, and keeps icons from repeating
inside one video and across the last few videos. Pure rules, no AI call, no network."""
import re, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICONS = re.findall(r'^  (\w+)\(\) \{', (ROOT / 'engine/src/core/icons.js').read_text(encoding='utf-8'), re.M)

# icon -> words that make it the right picture (first match wins ties, so the specific ones come first)
HINTS = {
    'oil_barrel': r'\b(oil|crude|brent|opec|barrels?|petrol|gasoline|diesel)\b',
    'bitcoin': r'\b(bitcoin|btc|crypto\w*|ethereum|blockchain|stablecoins?|tokens?)\b',
    'euro': r'\b(euros?|eurozone|ecb|european|europe)\b',
    'pound': r'\b(pounds?|sterling|uk|britain|british|bank of england|boe)\b',
    'rupee': r'\b(rupees?|india|indian|rbi|sensex|nifty)\b',
    'gold_bar': r'\b(gold|silver|bullion|commodit\w+)\b',
    'chip': r'\b(chips?|semiconductors?|nvidia|gpus?|tsmc|intel|silicon|processors?)\b',
    'satellite': r'\b(satellites?|starlink|orbit|spacex|space)\b',
    'chat_bubble': r'\b(chatbots?|chatgpt|assistants?|conversations?|messages?|llms?|prompts?|replies|reply|chat)\b',
    'robot': r'\b(robots?|robotics|automation|automated|humanoids?|agents?)\b',
    'network': r'\b(neural|networks?|models?|machine learning|algorithms?|training|ai|artificial)\b',
    'code': r'\b(code|coding|software|developers?|programmers?|apps?|github|open source)\b',
    'server': r'\b(servers?|cloud|data ?centers?|data ?centres?|hosting|aws|azure|infrastructure)\b',
    'database': r'\b(data|databases?|records|breach|leak|datasets?|storage)\b',
    'laptop': r'\b(laptops?|computers?|pcs?|remote work|devices?)\b',
    'phone': r'\b(phones?|smartphones?|iphone|android|mobile|samsung|apple)\b',
    'brain': r'\b(brain|intelligence|reasoning)\b',
    'battery': r'\b(batter(y|ies)|lithium|charging|evs?)\b',
    'car': r'\b(cars?|vehicles?|automakers?|tesla|automotive)\b',
    'plane': r'\b(airlines?|flights?|planes?|airports?|boeing|airbus|travel)\b',
    'wind': r'\b(wind|renewables?|energy|electricity|turbines?)\b',
    'solar': r'\b(solar|sun)\b',
    'fuel': r'\b(fuel|gas prices|energy bills?)\b',
    'factory': r'\b(factory|factories|manufactur\w+|industr\w+|plants?|production|assembly)\b',
    'ship': r'\b(ships?|shipping|exports?|imports?|trade|tariffs?|cargo|ports?|containers?|supply chains?)\b',
    'truck': r'\b(trucks?|deliver\w*|logistics|freight|transport\w*)\b',
    'wheat': r'\b(food|grains?|wheat|farms?|farmers?|crops?|agricultur\w+|harvest|groceries|bread)\b',
    'store': r'\b(stores?|retail\w*|malls?|supermarkets?|grocery|walmart)\b',
    'shopping_bag': r'\b(shop\w*|consumers?|sales|purchases?|buyers?|black friday)\b',
    'cart': r'\b(carts?|e-?commerce|amazon|online shopping)\b',
    'price_tag': r'\b(prices?|discounts?|cheaper|expensive|pricing)\b',
    'credit_card': r'\b(credit|debit|cards?|visa|mastercard|swipe|payments?|bnpl)\b',
    'piggy_bank': r'\b(sav(e|es|ing|ings)|piggy|deposits?|emergency fund|nest egg)\b',
    'wallet': r'\b(wallets?|spend\w*|expenses?|purse)\b',
    'dollar_bill': r'\b(dollars?|bills?|banknotes?|cash|salary|salaries|wages?|paychecks?|income|pay)\b',
    'receipt': r'\b(tax|taxes|invoices?|receipts?|fines?|penalt(y|ies)|deductions?|refunds?)\b',
    'calculator': r'\b(calculat\w+|budgets?|math|total|sum|estimates?)\b',
    'percent': r'(%|\b(percent|rates?|inflation|interest|yields?|apr|basis points?)\b)',
    'pie_chart': r'\b(portfolio|funds?|etfs?|allocation|split|share of|stake|market share|index)\b',
    'candles': r'\b(stocks?|shares|markets?|nasdaq|dow|s&p|trading|traders?|rally|selloff|wall street|equit(y|ies))\b',
    'chart_down': r'\b(fall\w*|fell|drop\w*|plunge\w*|slump\w*|declin\w+|crash\w*|lower|loss\w*|shrink\w*|slows?|slowed|stalls?|stalled|cuts?)\b',
    'chart_up': r'\b(rise|rises|rose|rising|jump\w*|surge\w*|soar\w*|gains?|growth|grows|grew|higher|record high|boom\w*)\b',
    'bar_chart': r'\b(gdp|economy|economic|output|statistics|survey|figures|data shows)\b',
    'house': r'\b(homes?|houses?|housing|rent\w*|propert(y|ies)|real estate)\b',
    'key': r'\b(loans?|mortgages?|lend\w*|borrow\w*|unlock\w*|access)\b',
    'bank': r'\b(banks?|banking|fed|federal reserve|central bank|lenders?|reserve bank)\b',
    'scales': r'\b(laws?|legal|regulat\w+|lawsuits?|antitrust|fair\w*|balance)\b',
    'gavel': r'\b(judges?|court|rulings?|sue\w*|trial|verdict)\b',
    'briefcase': r'\b(compan(y|ies)|business\w*|ceos?|firms?|jobs?|hiring|layoffs?|employ\w+|workers?|career|mergers?|acquisitions?|deals?)\b',
    'magnifier': r'\b(investigat\w+|probe|audit\w*|inspect\w*|scrutin\w+|review\w*|research|study)\b',
    'calendar': r'\b(dates?|deadlines?|weeks?|months?|quarters?|schedule\w*|due)\b',
    'megaphone': r'\b(announce\w*|launch\w*|campaigns?|ads?|advertis\w+|marketing)\b',
    'bell': r'\b(alerts?|notices?|alarm|notifications?)\b',
    'target': r'\b(goals?|targets?|aim\w*|plans?|forecasts?)\b',
    'shield': r'\b(protect\w*|security|safe\w*|insurance|fraud|scams?|cyber\w*|privacy)\b',
    'lock': r'\b(encrypt\w*|locks?|locked|passwords?|secure)\b',
    'warning': r'\b(risks?|warnings?|danger\w*|threats?|crisis|collapse\w*|bubble|default\w*)\b',
    'people': r'\b(people|households?|citizens|population|employees|families)\b',
    'person': r'\b(investors?|customers?|savers?|borrowers?|person)\b',
    'globe': r'\b(global\w*|world\w*|international|countries)\b',
    'clock': r'\b(hours?|minutes?|delays?|wait\w*|years?)\b',
    'trophy': r'\b(wins?|won|record|best|top|leaders?|largest|biggest)\b',
    'document': r'\b(documents?|filings?|contracts?|rules|policy|agreements?|papers?)\b',
    'news': r'\b(news|reported|headlines?)\b',
    'graduation': r'\b(students?|schools?|colleges?|education|degrees?)\b',
    'hospital': r'\b(health\w*|hospitals?|medical|pharma\w*)\b',
    'coins_stack': r'\b(coins?|cost\w*|worth|billions?|millions?|trillions?|revenues?|profits?|earnings|fees?|money)\b',
}
HINTS = {k: re.compile(v, re.I) for k, v in HINTS.items() if k in ICONS}
FILLER = {'bolt', 'star', 'check', 'bulb', 'gear'}       # fit anything, so they say nothing: only kept when the words really ask for them
POOLS = {
    'personal_finance': ['dollar_bill', 'piggy_bank', 'wallet', 'credit_card', 'calculator', 'coins_stack', 'percent', 'receipt', 'house', 'key', 'pie_chart', 'price_tag'],
    'business_economics': ['briefcase', 'factory', 'ship', 'truck', 'bar_chart', 'bank', 'scales', 'store', 'globe', 'price_tag', 'oil_barrel', 'candles'],
    'tech_ai': ['network', 'chip', 'server', 'database', 'code', 'laptop', 'robot', 'chat_bubble', 'satellite', 'brain', 'phone', 'screen'],
}


def rank(text):
    """icons whose words appear in the text, best first (more hits first, then the list order above)."""
    t = str(text or '')
    sc = [(len(h.findall(t)), -i, k) for i, (k, h) in enumerate(HINTS.items())]
    return [k for n, _, k in sorted(sc, reverse=True) if n > 0]


def guide():
    """the compact picture guide shown to the writer: icon = the words it stands for."""
    out = {}
    for k, h in HINTS.items():
        t = h.pattern
        t = re.sub(r'^\(?%\|\\b\(|^\\b\(|\)\\b\)?$|\)\)$', '', t)
        t = re.sub(r'\([^()]*\)', '', t)              # inner groups like (y|ies)
        t = re.sub(r'\\w[*+]|\\b|[()?\\]', '', t).replace('%|', '% ')
        words = [w.strip() for w in t.split('|') if w.strip() and len(w.strip()) > 1]
        out[k] = ' / '.join(dict.fromkeys(words[:4]))
    return out


def recent(n=2):
    try:
        h = json.loads((ROOT / 'state/published.json').read_text(encoding='utf-8'))
    except Exception:
        return []
    out = []
    for e in h[-n:]:
        out += [i for i in (e.get('icons') or []) if i in ICONS]
    return out


def _slot_text(sc, line_text, kind, which=None):
    if kind == 'step':
        return f"{which.get('text', '')}"
    if kind == 'side':
        return f"{which.get('title', '')} {which.get('sub', '')}"
    parts = []
    for k in ('headline', 'value', 'label', 'title', 'from', 'to', 'who', 'says', 'q'):
        if sc.get(k):
            parts.append(str(sc[k]))
    if isinstance(sc.get('items'), list):
        parts += [str(i) for i in sc['items']]
    if isinstance(sc.get('bars'), list):
        parts += [str(b.get('label', '')) for b in sc['bars'] if isinstance(b, dict)]
    own = ' '.join(parts)
    return f'{own} {own} {line_text}'          # what the picture itself says counts double


def diversify(lines, genre='business_economics', topic_text='', recent_icons=None):
    """lines: [{'text', 'scene'}]. Rewrites icons in place. Returns the list of icons the video uses.
    Rules: the picture must fit the words; never twice in one video; avoid the last videos' pictures when something else fits."""
    rec = set(recent() if recent_icons is None else recent_icons)
    pool = [p for p in POOLS.get(genre, POOLS['business_economics']) if p in ICONS]
    used = []
    topic_rank = rank(topic_text)

    def choose(cur, text, extra=()):
        best = [b for b in rank(text) if b in ICONS and b not in FILLER]
        ok = (cur in ICONS and cur not in used and (cur not in FILLER or rank(text)[:1] == [cur])
              and (cur not in rec or cur in best[:2]))
        if ok:
            return cur
        fresh = [b for b in best[:3] if b not in used]            # what the words are about wins, even if it was used lately
        if fresh:
            return fresh[0]
        for b in best[3:] + list(extra) + pool:
            if b not in used and b in ICONS and b not in FILLER and b not in rec:
                return b
        for b in best + list(extra) + pool + [i for i in ICONS if i not in FILLER]:
            if b not in used and b in ICONS and b not in FILLER:
                return b
        return cur if cur in ICONS else pool[0]

    for ln in lines:
        sc = ln.get('scene') or {}
        if sc.get('type') == 'cta':
            continue
        if sc.get('type') == 'flow' and isinstance(sc.get('steps'), list):
            for s in sc['steps']:
                if str(s.get('text', '')).strip() == '?':
                    s['icon'] = 'question'; continue
                s['icon'] = choose(str(s.get('icon', '')), _slot_text(sc, ln['text'], 'step', s) + ' ' + '', [])
                used.append(s['icon'])
        if sc.get('type') == 'compare':
            for side in ('left', 'right'):
                if isinstance(sc.get(side), dict):
                    c = sc[side]; c['icon'] = choose(str(c.get('icon', '')), _slot_text(sc, ln['text'], 'side', c), [])
                    used.append(c['icon'])
        if sc.get('type') not in ('flow', 'compare'):
            sc['icon'] = choose(str(sc.get('icon', '')), _slot_text(sc, ln['text'], 'scene'), topic_rank)
            used.append(sc['icon'])
        ln['scene'] = sc
    return used
