/* Add pieces here. Titles and captions are plain text.
   Article html is a short string of <p> blocks.
   Optional image is a site-relative path, for example
   "articles/images/slug.jpg", with image_alt.
   Optional voices on an article is the list of X handles quoted or credited
   in it, without the @, for example voices: ["Beliveinspx6900", "SPXReigns"].
   They appear as "Voices in this story" under the byline and are added to the
   Share on X text. Leave it out for essays and pieces with no quoted handles.
   Never list FlipTheStock.
   Meme src is a path from the memes folder, for example "wall/poster.jpg".
   Optional width and height on memes and video posters are the intrinsic pixel size.
   Meme href, when set, is an https link back to the X post.
   Optional nominated_by on a meme or video is the X handle of the reader who
   nominated it, without the @, for example nominated_by: "handle".
   It appears beside the credit as "Reader’s pick · nominated by @handle".
   Leave it out unless a reader really nominated the pick. Never list FlipTheStock.
   date on a meme or video is the day it was added to the site, YYYY-MM-DD
   in America/Edmonton (Mountain time). The homepage stamp uses this,
   falling back to the original post or upload date for older entries.
   Video id is the 11-character YouTube id.
   Events: soonest dated items first, then standing regulars, then recent past.
   Fields: id, type (online|in-person), title, host, start, end, timezone,
   location, url, source, recurring, inferred, standing, note.
   Optional article is the slug of a related story on this site.
   start and end are ISO 8601 UTC. standing regulars omit start (no fake date).
   inferred means the occurrence has not been posted yet for that week.
   Upcoming items drop off once end, or start plus two hours, has passed. */
window.STACKS = {
  /* voiceDescriptions: generated from data/voices.json by _tools/build_voices.py. Edit data/voices.json, not here. */
  voiceDescriptions: {
    "gg1nvestments": "A crypto community builder and adviser with about 54,000 followers on X, who said he had become a long-term SPX6900 holder.",
    "szelesmarton": "An account that tracks long-term holding.",
    "0xsnipp0": "An SPX6900 holder and author who published the book SPX6900: Beyond the Meme.",
    "spxreigns": "A holder account on X.",
    "aeon1414": "An account whose X profile carries the name of the Amsterdam conference.",
    "muststopmurad": "Murad Mahmudov, an investor and SPX6900’s best-known backer.",
    "jessewldn": "Jesse Walden, founder of Variant, a firm that funds crypto start-ups.",
    "matthew_c_beck": "Matt Beck, a fund founder who once worked at the crypto fund manager Grayscale.",
    "circle2104": "A smaller account that asked whether Murad’s idea was being pushed too far.",
    "realcryptocow": "A long-time holder who calls themselves “Aeon #615”.",
    "grillapetrw": "A Miami-based holder.",
    "countrybitcoin": "A holder who runs a weekly markets show.",
    "leongaban": "A member of the SPX6900 community in Austin, Texas.",
    "spx6900": "The official SPX6900 account on X.",
    "_seal_org": "The Security Alliance (SEAL), a crypto security group that runs SEAL 911, a free emergency hotline.",
    "mikeflipthe500": "A holder who has spent a year building the AeonTerminal, a web portal for SPX6900 holders, and co-hosts the weekly Mondaeon Space.",
    "_czarcan_": "An Aeon posting an SPX6900 video edit to Reddit every day for 100 days.",
    "sebstrail": "The host of Mondaeon, the weekly Monday SPX6900 Space, who also hosts London chapter meetups.",
    "wallstreetbets": "The WallStreetBets account on X, which has about 2.15 million followers.",
    "blknoiz06": "The trader known as Ansem.",
    "bullpenfi": "The account of Bullpen, a trading platform."
  },
  /* /voiceDescriptions */
  articles: [
    {
      "slug": "back-to-holding",
      "kicker": "Community",
      "title": "A crypto community builder became an SPX6900 holder and called for a return to holding",
      "date": "2026-12-15",
      "dek": "@GG1nvestments, a crypto adviser with about 54,000 followers on X, said he will hold SPX6900 for the long term, arguing that crypto has come to reward traders and fee-takers over the people who hold.",
      "image": "articles/images/back-to-holding.jpg",
      "image_alt": "A man in a corduroy jacket switches off the last glowing screen in a row of old trading monitors, with a young potted tree in a sunlit window behind him.",
      "image_width": 1152,
      "image_height": 864,
      "voices": [
        "GG1nvestments",
        "SzelesMarton"
      ],
      "html": [
        "<p>On Monday, 14 December, a well-known crypto account told its followers it had become a long-term SPX6900 holder. It argued that crypto now rewards traders, though holders are the ones who make it grow. For Aeons, as SPX6900 holders call themselves, it was a public vote for the idea their community is built on.</p>",
        "<p>The account is <a href=\"https://x.com/GG1nvestments\">@GG1nvestments</a>. Its profile describes a crypto community builder and adviser. It has about 54,000 followers. In <a href=\"https://x.com/GG1nvestments/status/2132489289636163927\">a long post</a>, he wrote: “I'm officially a #SPX6900 hodler. We don't need more traders, we need more believers.” A “hodler” is crypto slang for someone who buys and holds instead of trading.</p>",
        "<p>He said crypto had drifted towards constant trading and switching between coins. In his view, the people making money are often those “collecting fees from launches, launchpads and trading.” Launchpads are websites that let anyone create a new token in minutes. Holders, he wrote, are “left gambling against each other.” He called SPX6900 “the strongest example” of a different path. He said he would keep buying small amounts on a regular schedule, a habit known as dollar-cost averaging.</p>",
        "<p>By Tuesday morning the post had nearly 600 likes and 115 reposts. Many replies welcomed him to the “Cognisphere”, a name holders use for their wider community. <a href=\"https://x.com/SzelesMarton/status/2132466074700386650\">@SzelesMarton</a>, an account that tracks long-term holding, replied: “Let's flip the stock market together!” Earlier this month, this site reported that <a href=\"../../articles/held-for-a-year/\">more than half of SPX6900 had not moved in a year</a>.</p>",
        "<p>One account changing course does not move a market, and he did not say how much he holds. What stands out is the reason he gave. He ended his post with a phrase Aeons use to say the price is not the point: “There is no chart.”</p>"
      ]
    },
    {
      "slug": "beyond-the-meme",
      "kicker": "Community",
      "title": "An Aeon has published a book about SPX6900 and the belief behind it",
      "date": "2026-12-14",
      "dek": "A holder released SPX6900: Beyond the Meme on Amazon, a book about the community’s culture and beliefs that gives newcomers a longer way in than a feed of posts.",
      "image": "articles/images/beyond-the-meme.jpg",
      "image_alt": "A new paperback with a blank cream cover and a single teal brushstroke lies on a worn wooden desk beside a typewriter, manuscript pages and a steaming mug.",
      "image_width": 1152,
      "image_height": 864,
      "voices": [
        "0xSnipp0"
      ],
      "html": [
        "<p>On Sunday, 13 December, an SPX6900 holder put a book about the community on sale. It is called <em>SPX6900: Beyond the Meme</em>. For readers who want more than short posts, it offers a longer way in.</p>",
        "<p>The author posts on X as <a href=\"https://x.com/0xSnipp0\">@0xSnipp0</a>. The account calls itself an SPX6900 “maxi”, short for maximalist: someone who believes in one asset above all others. On Friday, 11 December, the author <a href=\"https://x.com/0xSnipp0/status/2131372580942553342\">teased the project</a>. They described a book “exploring the history, culture, psychology and collective belief behind SPX6900.” They added: “Not just another crypto book. A book about the movement.”</p>",
        "<p>Two days later, the author <a href=\"https://x.com/0xSnipp0/status/2132189506057150475\">said it was live</a>. It is sold on Amazon as a <a href=\"https://www.amazon.com/dp/B0HVXRB9FJ\">Kindle e-book</a> and a <a href=\"https://www.amazon.com/dp/B0HVY4ZGYY\">paperback</a>. The full title adds <em>Internet Culture, the Memecoin Supercycle and the Economics of Belief</em>. A memecoin is a token built around internet culture rather than a company. The author <a href=\"https://x.com/0xSnipp0/status/2132191045865844910\">lists the prices</a> as US$4.99 and US$9.99. They call it an independent book and say plainly that they hold SPX6900.</p>",
        "<p>Aeons, as holders call themselves, passed the news around quickly. The announcement drew more than 100 likes, and many holder accounts reposted it. The Kindle listing calls it Book 1 of “The Conviction Series”, which suggests more may follow.</p>",
        "<p>It joins a small shelf of books by holders. Others, such as <a href=\"https://www.amazon.com/dp/B0FC4BGVKJ\"><em>SPX6900: Stop Trading, Start Believing!</em></a>, are already on Amazon. This site has not read the new book, so it cannot say how well it tells the story. Still, it marks a quiet change. A community that grew up on posts and memes now has a record that can sit on a shelf.</p>"
      ]
    },
    {
      "slug": "rewards-in-spx6900",
      "kicker": "Ecosystem",
      "title": "Coinbase card holders say they can now earn rewards in SPX6900",
      "date": "2026-12-11",
      "dek": "Holders report that Coinbase’s US credit card now lets them take their purchase rewards in SPX6900, a new everyday way to collect the token, though Coinbase has not announced it.",
      "image": "articles/images/rewards-in-spx6900.jpg",
      "image_alt": "An older woman in a mustard cardigan hands a plain credit card to a young cashier at a 1970s grocery store checkout, beside a bag of bread and apples.",
      "image_width": 1152,
      "image_height": 864,
      "voices": ["Beliveinspx6900", "SPXReigns", "aeonwassie"],
      "html": [
        "<p>On Thursday, 10 December, word spread among Aeons, as SPX6900 holders call themselves, that a Coinbase credit card can now pay its rewards in SPX6900. If that holds, some people can collect the token from everyday shopping, without placing a trade.</p>",
        "<p>Coinbase is one of the largest crypto exchanges in the United States. Its Coinbase One Card is a credit card issued with American Express. It comes with Coinbase One, a paid membership. Cardholders get <a href=\"https://help.coinbase.com/en/creditcard/benefits-features\">2% to 4%</a> of their spending back, depending on how much they keep on Coinbase.</p>",
        "<p>The tip first appeared on Wednesday evening. <a href=\"https://x.com/Beliveinspx6900/status/2130862328728170858\">@Beliveinspx6900</a> posted that card holders “can get rewards in $spx6900 now”. On Thursday, the holder account <a href=\"https://x.com/SPXReigns/status/2131107094611050694\">@SPXReigns</a> repeated it: “Coinbase now offers the ability to earn #SPX6900 using their credit card!” In the replies, <a href=\"https://x.com/aeonwassie/status/2131173568088060241\">@aeonwassie</a> said he had checked and switched his own rewards to SPX6900.</p>",
        "<p>The card’s <a href=\"https://www.coinbase.com/legal/creditcard/rewards\">rewards terms</a> explain how this can work. Rewards are paid in bitcoin unless the holder picks something else. That can be cash, a stock, or a cryptocurrency that can be bought on Coinbase. The terms also say not every cryptocurrency is offered. Coinbase has not announced SPX6900 as a choice, and this site could not confirm when it was added.</p>",
        "<p>For SPX6900, it is a small link to ordinary life. Many holders talk about buying a little every day, and this lets card users build up the token from groceries and bills instead. The card is only open to people in the United States, so most Aeons elsewhere cannot use it. @SPXReigns has already asked when Robinhood, a popular US trading app, might list SPX6900 as well. For now, the news has travelled the usual way, from one holder’s phone to the next.</p>"
      ]
    },
    {
      "slug": "barcelona-in-may",
      "kicker": "Event",
      "title": "Aeons are planning a second European conference, in Barcelona next May",
      "date": "2026-12-10",
      "dek": "SPX6900 holders plan to meet in Barcelona on 8 May 2027, a year after their first European conference in Amsterdam, but the venue and tickets are not yet set.",
      "image": "articles/images/barcelona-in-may.jpg",
      "image_alt": "A boarding pass and a passport on a mosaic caf\u00e9 table in Barcelona, with steam from an espresso rising into a small paper aeroplane, the sea and Park G\u00fcell behind.",
      "image_width": 1280,
      "image_height": 720,
      "voices": ["MogSupporter", "aeon1414", "xOllywood35", "MustStopMurad"],
      "html": [
        "<p>On Thursday, 10 December, a holder asked Aeons, as SPX6900 holders call themselves, to start building excitement for their next big gathering. It is a second European SPX6900 conference, planned for Barcelona on Saturday, 8 May 2027. For holders in Europe, it is the clearest date yet to meet in person next year.</p>",
        "<p>The call came from <a href=\"https://x.com/MogSupporter/status/2130970658020466798\">@MogSupporter</a>, who posted a short video and wrote: “Time to build the hype!” The plan itself is a few weeks old. On 27 November, <a href=\"https://x.com/aeon1414/status/2126318661891682628\">@aeon1414</a>, whose X profile carries the name of the Amsterdam conference, wrote that work on the next European conference had begun. “Not everything is sorted yet,” the post said. It asked who would come, to help choose the size of the venue.</p>",
        "<p>The first European conference took place in Amsterdam on 9 May 2026. It was held in the city’s former stock exchange building. Since then, holders have been posting “See you in Barcelona 2027” under their memories of that day. Details are on this site’s <a href=\"../../events/\">Gatherings page</a>.</p>",
        "<p>Early interest is real but mixed. In a <a href=\"https://x.com/aeon1414/status/2126318926875258970\">poll</a> that came with the plan, 29 people said they were in, 31 said maybe and 64 said they could not come. Some are already planning trips. <a href=\"https://x.com/xOllywood35/status/2126430239031017779\">@xOllywood35</a> said he will fly in from Prague and bring a friend. @aeon1414 <a href=\"https://x.com/aeon1414/status/2128251394557878670\">replied</a> that they “should hit at least 333 aeons this time”.</p>",
        "<p>The timing fits a message from Murad Mahmudov, an investor and SPX6900’s best-known backer. On Wednesday, he <a href=\"https://x.com/MustStopMurad/status/2130718923242844559\">wrote</a> that “Community is KING.” Much is still unknown. No venue, ticket price or schedule has been announced. @aeon1414 promised more details “in the coming weeks”. Until then, Barcelona is a date on the calendar, and a reason for Aeons across Europe to meet.</p>"
      ]
    },
    {
      slug: "crypto-needs-an-enemy",
      kicker: "Community",
      title: "A crypto investor said crypto needs a rival. Aeons pointed to the stock market",
      date: "2026-12-09",
      dek: "Jesse Walden, whose firm Variant funds crypto start-ups, argued that crypto grows by pushing back against powerful institutions, and SPX6900’s backers answered that this is exactly what their token stands for.",
      image: "articles/images/crypto-needs-an-enemy.jpg",
      image_alt: "Seen from behind, a crowd of 1970s-style families and office workers stands on a glossy chrome plaza facing a large columned stone building under a blue sky of glowing light rings and stars.",
      image_width: 1280,
      image_height: 720,
      voices: ["MustStopMurad", "jessewldn", "Matthew_C_Beck"],
      html: [
        "<p>On Wednesday, 9 December, Murad Mahmudov sent a short reply to one of crypto’s best-known investors: “<a href=\"https://x.com/MustStopMurad/status/2130596809349406856\">look into SPX6900</a>.” It ended a few days of posts about why crypto exists at all. For holders, it put their token’s purpose in front of a new and influential audience.</p>",
        "<p>The investor is Jesse Walden, founder of Variant, a firm that funds crypto start-ups. He posts as <a href=\"https://x.com/jessewldn\">@jessewldn</a> to about 107,000 followers. On Saturday, he <a href=\"https://x.com/jessewldn/status/2129330740311855127\">wrote</a> that ideas spread more easily when they have “an adversary that nobody likes”. On Sunday, he <a href=\"https://x.com/jessewldn/status/2129656847795732852\">added</a> that “crypto thrives with a populist adversary”: it grows when ordinary people push back against a powerful rival. He named three: governments and big banks, big tech, and next the big artificial intelligence companies.</p>",
        "<p>On Monday, he went further. Cryptocurrencies, he <a href=\"https://x.com/jessewldn/status/2130080385908281731\">wrote</a>, “were born as an expression of populist frustrations with income inequality and the lack of a say” in how those institutions are run.</p>",
        "<p>Aeons, as SPX6900 holders call themselves, saw their own story in this. Their rallying cry is to “flip the stock market”: to grow larger than the world’s share markets. On Tuesday, Matt Beck, a fund founder who once worked at the crypto fund manager Grayscale, <a href=\"https://x.com/Matthew_C_Beck/status/2130416762021703895\">quoted</a> Walden’s post: “Still are. Primary use case.” He attached an SPX6900 image. Other holders replied with the slogan. Then Murad, the token’s loudest backer, <a href=\"https://x.com/MustStopMurad/status/2130595359504417124\">replied twice</a>. This site has covered <a href=\"../../articles/murad-doubles-down/\">his recent posts</a>.</p>",
        "<p>Walden has not answered in public. There is no sign that Variant holds SPX6900 or plans to. Nothing changed on the blockchain. Still, the exchange shows how holders see their token: as a cause with a clear rival, not just a trade. A respected investor had described that idea in his own words. Whether he looks closer is up to him.</p>"
      ]
    },
    {
      slug: "murad-doubles-down",
      kicker: "Community",
      title: "Murad called SPX6900 the “final evolution” of crypto as markets fell",
      date: "2026-12-08",
      dek: "SPX6900’s best-known backer, Murad Mahmudov, stepped up his case during a crypto sell-off, and critics asked whether he is pushing it too far.",
      image: "articles/images/murad-doubles-down.jpg",
      image_alt: "Seen from behind, a man in a tan 1970s suit stands on a glossy chrome rooftop under a starry blue sky of glowing rings, above a busy 1980s trading floor with drifting papers.",
      image_width: 1280,
      image_height: 720,
      voices: ["MustStopMurad", "circle2104", "Crypto_Maxi__"],
      html: [
        "<p>On Monday, 7 December, the best-known voice for SPX6900 made his boldest case yet. Murad Mahmudov wrote that it is the “final evolution” not just of memecoins, but of crypto itself. He said it during a deep sell-off across crypto. That timing is why both holders and critics paid attention.</p>",
        "<p>Murad is an investor who posts as <a href=\"https://x.com/MustStopMurad\">@MustStopMurad</a> to more than 720,000 followers. He did not create SPX6900. He became its loudest backer later, as <a href=\"../../articles/murad-showed-up-later/\">this site has explained</a>. He is known for the “memecoin supercycle” idea: that memecoins, tokens built on shared belief, could grow far bigger than most expect.</p>",
        "<p>His day began with a <a href=\"https://x.com/MustStopMurad/status/2129934214447742977\">short post</a>: “Crypto has forgotten how to dream. SPX6900 is bringing that back.” He added the community’s target: “$69 Trillion and not a cent less.” Later he <a href=\"https://x.com/MustStopMurad/status/2129972233745445201\">predicted</a> that crypto would hit bottom before stocks, and the biggest memecoins first. Then came the <a href=\"https://x.com/MustStopMurad/status/2130013607182340564\">“final evolution” post</a>. He admitted it “sounds ‘delusional’ today”. He said it would look like vision in three years. The three posts drew close to 2,900 likes.</p>",
        "<p>Not everyone agreed. A smaller account, <a href=\"https://x.com/circle2104/status/2130014471456473531\">@circle2104</a>, asked if the idea was being “pushed too far”. It cited reported, unconfirmed figures showing Murad’s holdings far below their peak. It noted he reportedly bought in far cheaper than most. Its advice: “Never confuse an influencer’s conviction with your own risk-reward.” Another holder, <a href=\"https://x.com/Crypto_Maxi__/status/2129955395976430080\">@Crypto_Maxi__</a>, argued SPX6900 cannot reach $69 trillion alone.</p>",
        "<p>For holders, nothing changed on the blockchain. No product, listing or deal came with the posts. What they show is that the token’s best-known voice is not softening his message as markets fall. Whether that is vision or overreach is the question his critics are asking. Only the next few years can answer it.</p>"
      ]
    },
    {
      slug: "held-for-a-year",
      kicker: "The record",
      title: "More than half of SPX6900 has not moved in a year",
      date: "2026-12-07",
      dek: "About 55 per cent of the tokens on Ethereum have stayed in the same wallets for more than a year, a sign that most owners are holding on through a steep sell-off.",
      image: "articles/images/held-for-a-year.jpg",
      image_alt: "A sunlit 1970s living room where a wooden chest and stacked chrome boxes sit wrapped in an overgrown vine, while through a wide window a chaotic trading crowd scatters under clouds and light rings swirl in a blue sky.",
      image_width: 1280,
      image_height: 720,
      voices: ["realcryptocow"],
      html: [
        "<p>On Sunday, 6 December, a holder shared data on how long SPX6900 has sat still. About 55 per cent of the tokens on Ethereum had not moved in more than a year. Only about 6 per cent had moved in the past month. The figures come during a steep sell-off across crypto. They offer a way to measure whether owners are still holding on.</p>",
        "<p>The chart was posted by <a href=\"https://x.com/realcryptocow/status/2129654541587304958\">@realcryptocow</a>, a long-time holder who calls themselves “Aeon #615”. <a href=\"../../articles/they-call-themselves-aeons/\">Aeons</a> is the community’s name for SPX6900 holders. Glassnode, a crypto data company, made the chart. It splits the supply by how long each token has sat unmoved on Ethereum. For Thursday, 3 December, it put 31.6 per cent at one to two years unmoved. Another 18.8 per cent had sat for two to three years. A further 4.7 per cent had sat for three years or more.</p>",
        "<figure class=\"article-chart\"><figcaption class=\"article-chart-title\" id=\"held-chart-title\">Share of SPX6900 on Ethereum unmoved, by time held</figcaption><div class=\"article-chart-plot\" role=\"img\" aria-labelledby=\"held-chart-title\" aria-describedby=\"held-chart-desc\"><p class=\"vh\" id=\"held-chart-desc\">31.6 per cent held for one to two years, 18.8 per cent for two to three years, and 4.7 per cent for three years or more. Together, about 55 per cent has not moved in more than a year. About 6 per cent moved in the past month.</p><ul class=\"article-chart-bars\"><li><span class=\"article-chart-label\">1–2 years</span><span class=\"article-chart-track\"><span class=\"article-chart-fill\" style=\"--share: 31.6\"></span></span><span class=\"article-chart-value\">31.6%</span></li><li><span class=\"article-chart-label\">2–3 years</span><span class=\"article-chart-track\"><span class=\"article-chart-fill\" style=\"--share: 18.8\"></span></span><span class=\"article-chart-value\">18.8%</span></li><li><span class=\"article-chart-label\">3 years or more</span><span class=\"article-chart-track\"><span class=\"article-chart-fill\" style=\"--share: 4.7\"></span></span><span class=\"article-chart-value\">4.7%</span></li></ul><div class=\"article-chart-axis\" aria-hidden=\"true\"><span class=\"article-chart-axis-spacer\"></span><div class=\"article-chart-axis-scale\"><span>0</span><span>10</span><span>20</span><span>30</span><span>40%</span></div><span class=\"article-chart-axis-end\"></span></div></div><p class=\"article-chart-note\">About 55 per cent unmoved for more than a year. About 6 per cent moved in the past month.</p><p class=\"article-chart-source\">Source: Glassnode via <a href=\"https://x.com/realcryptocow/status/2129654541587304958\">@realcryptocow</a>, chart dated 3 Dec 2026. Ethereum only; figures read from chart.</p></figure>",
        "<p>The post also said SPX6900 has more than 48,500 holders. That is more than when its price was near its record high. Ethplorer, a public Ethereum explorer, listed <a href=\"https://ethplorer.io/address/0xe0f63a424a4439cbe457d80e4f4b51ad25b2c56c\">49,835 wallets</a> holding the token on Monday.</p>",
        "<p>For holders, this matters because SPX6900 has no company, earnings or product behind it. Its value rests on people believing in it and keeping it. How long tokens stay put is one of the few ways to measure that belief. The figures have limits. The chart covers Ethereum only. Tokens on exchanges still count as unmoved. So do those locked in bridges to Base and Solana, or sitting in wallets whose owners have lost access. The claim that holder numbers now exceed those near the record high has not been independently checked. The chart records what holders have done, not what they will do next.</p>"
      ]
    },
    {
      slug: "art-basel-miami-party",
      kicker: "Event",
      title: "SPX6900 holders held a party in Miami during Art Basel week",
      date: "2026-12-04",
      dek: "More than 200 people signed up for a free SPX6900 party in Miami on Friday night, during the city’s biggest art week.",
      image: "articles/images/art-basel-miami-party.jpg",
      image_alt: "A group of people in 1970s plaid shirts and denim talk outside a pastel art-deco building at dusk, with palm trees, string lights, paintings on easels, chrome sculptures and swirling rings of light in the sky.",
      image_width: 1280,
      image_height: 720,
      voices: ["sky6900", "GrillapeTRW", "CountryBitcoin", "1watchoholics", "Solidsnake037", "aeon_kn", "aeon1414"],
      html: [
        "<p>On Friday, 4 December, SPX6900 holders held a community party in Miami. It was timed to Art Basel Miami Beach, one of the world’s largest art fairs. By Friday morning, 208 people had signed up on the event’s <a href=\"https://luma.com/x6ngu1f8\">listing</a>. The party matters because holders do much of SPX6900’s promotion themselves, and they mostly meet online.</p>",
        "<p>Art Basel is a Swiss organiser of art fairs. Its Miami Beach edition draws galleries, collectors and tourists each December. The week around it is called Miami Art Week. The SPX6900 party was a side event that week, not part of the fair itself.</p>",
        "<p>It was listed on Luma, a website for event invitations and sign-ups, and hosted by Marie Rose. It ran from 6pm to 2am local time at 2812 NW 2nd Ave, with free entry. The listing called it a chance to “network IRL and celebrate the culture developing around SPX6900”. <a href=\"https://x.com/sky6900/status/2128220026838605903\">@sky6900</a> posted that drinks, DJs and karaoke were planned.</p>",
        "<p><a href=\"https://x.com/GrillapeTRW/status/2125699848380776613\">@GrillapeTRW</a>, a Miami-based holder who had been <a href=\"https://x.com/GrillapeTRW/status/2126724498405683651\">handing out flyers</a>, posted 100 confirmed guests on 25 November. He posted <a href=\"https://x.com/GrillapeTRW/status/2127773587150938122\">128 on 1 December</a>, adding that many had probably not heard of SPX6900 until recently. <a href=\"https://x.com/CountryBitcoin/status/2127784462465577014\">@CountryBitcoin</a> cancelled his weekly markets show to attend. On Thursday, <a href=\"https://x.com/1watchoholics/status/2128641602818379938\">@1watchoholics</a> posted video of a digital billboard truck fitted with LED screens. It showed SPX6900 artwork and the “flip the stock market” slogan.</p>",
        "<p>For holders, in-person events are where online belief becomes a community people can meet. <a href=\"https://x.com/Solidsnake037/status/2128631225057247672\">@Solidsnake037</a> and <a href=\"https://x.com/aeon_kn/status/2128769105205313973\">@aeon_kn</a> both called Miami the fourth SPX6900 conference in a year. Accounts differ on how long the Miami event has run. @sky6900 called it the third annual. <a href=\"https://x.com/aeon1414/status/2128248136472895920\">@aeon1414</a> recalled the first Miami conference as last year. It is also not known whether the evening was recorded or streamed. Details are on this site’s <a href=\"../../events/\">Gatherings page</a>.</p>"
      ]
    },
    {
      slug: "austin-beginners-meetup",
      kicker: "Event",
      title: "Austin’s SPX6900 group invited beginners to a Saturday meetup",
      date: "2026-12-03",
      dek: "Local SPX6900 holders in Austin, Texas, invited people new to crypto to a free café meetup on Saturday, 5 December, covering wallets and scam safety.",
      image: "articles/images/austin-beginners-meetup.jpg",
      image_alt: "Six people in 1970s sweaters talk around a café table with coffee cups, a map and a blank easel, under a blue sky with clouds and swirling rings of light.",
      image_width: 1280,
      image_height: 720,
      voices: ["leongaban"],
      html: [
        "<p>On Wednesday, 2 December, <a href=\"https://x.com/leongaban/status/2128261097400447099\">@leongaban</a> announced Austin’s next SPX6900 meetup. He is a member of the SPX6900 community in Austin, Texas. The listing he linked described a gathering for complete beginners, with no wallet or prior knowledge needed. It matters because it was aimed at people outside the community.</p>",
        "<p>Meetup, the site hosting the listing, lets local groups post events anyone can join. The <a href=\"https://www.meetup.com/crypto-curious-austin-bitcoin-memecoins-what-s-next/events/317678409/\">listing</a>, “Crypto Curious Austin: Bitcoin, Memecoins &amp; What’s Next”, set the meeting for Saturday, 5 December. The hours were 4pm to 7pm Austin time. The place was an outside table at the Central Market café, 4001 N Lamar Blvd. A member named Ilya hosted it. Planned topics included how crypto works, what a wallet is, and how to avoid scams. A wallet is the app or device that holds a person’s coins. The listing said the group is “a community, not financial advisors”. It promised “zero pressure to buy or hold any coin”. It is also listed on this site’s <a href=\"../../events/\">Gatherings page</a>.</p>",
        "<p>For SPX6900, the event matters for its pitch more than its size. Earlier gatherings, such as <a href=\"../../articles/london-aeons-met-in-the-rain/\">the London chapter’s</a> last month, were mostly for people already in the community. This one was aimed at outsiders, with a focus on safety basics. Wallet thefts have been in the news, including a well-known trader’s wallet drained in late November, <a href=\"../../articles/restraint-on-a-bad-day/\">as reported here</a>.</p>",
        "<p>Turnout is unknown. On Thursday morning, before the meeting, the listing showed four people signed up. The announcement had about 28 likes and six reposts. The official @spx6900 account had not posted about the event. @leongaban had promoted an earlier Austin meetup in November, which suggests a regular local group. The gathering was meant to welcome people new to crypto, and to teach them the basics in person.</p>"
      ].join("")
    },
    {
      slug: "chipping-in-for-the-emergency-line",
      kicker: "Ecosystem",
      title: "SPX6900 backed a group that helps after wallet hacks",
      date: "2026-12-02",
      dek: "The official account said the project had given money to the Security Alliance, which runs a free emergency line for people whose wallets are emptied by thieves, and told holders to contact the group if they are ever hacked.",
      image: "articles/images/chipping-in-for-the-emergency-line.jpg",
      image_alt: "Six people in 1970s sweaters and headsets sit at a wooden switchboard among clouds, one passing an envelope to another, under a starry sky with a chrome shield ringed by light.",
      image_width: 1280,
      image_height: 720,
      voices: ["spx6900", "_SEAL_Org", "1d34h4z4rd"],
      html: [
        "<p>On Tuesday, 1 December, the official <a href=\"https://x.com/spx6900/status/2127896925118812540\">@spx6900 account posted</a> “glad we could chip in!” It told holders: “Aeons, if you ever run into trouble onchain, hit up @_SEAL_Org!” Aeons is the community’s name for SPX6900 holders. The project was saying it had given money to the Security Alliance, or SEAL.</p>",
        "<p>SEAL is a crypto security group. It runs <a href=\"https://securityalliance.org/our-work/seal-911\">SEAL 911</a>, a free emergency hotline open around the clock. The line is for anyone facing an active or imminent security incident. That includes a drained wallet, one a thief has emptied by moving the tokens out. Volunteers can help assess what happened, try to stop further loss, and point people towards recovery.</p>",
        "<p>On 25 November, <a href=\"https://x.com/_SEAL_Org/status/2125659148050371065\">SEAL thanked</a> those who had donated or pledged to three projects. SEAL Intel tracks crypto threats and attackers. SEAL Security Frameworks publishes open security guidance. SEAL audit transparency is a public record of security audits of crypto projects. That support helped all three reach a fundraising vote by TheDAO Security Fund, which supports Ethereum security work. To reach the ballot, they needed enough outside backing. Specialists then vote on which projects get money. SEAL’s thank-you named @spx6900 among the backers.</p>",
        "<p>For holders, the post points to free help if they are hacked. It also shows SPX6900 backing security work used across crypto. On 24 November, a wallet belonging to Ansem, a well-known crypto trader, was drained, <a href=\"../../articles/restraint-on-a-bad-day/\">as reported here</a>. <a href=\"https://x.com/1d34h4z4rd/status/2127900625354797432\">One reply</a> called SEAL “the first people to reach out to” after a wallet is drained or hacked.</p>",
        "<p>Neither the official account nor SEAL said how much SPX6900 contributed, or to which project. They did not say whether it was a donation already paid or a pledge. At the time, the funding vote was still under way.</p>"
      ].join(""),
    },
    {
      slug: "hidden-utility",
      kicker: "Explained",
      title: "Hidden Utility",
      date: "2026-12-01",
      dek: "Most people believe that assets that derive their value from belief have no utility. A new essay argues that the utility is how a holder feels, and that the number of people who recognise themselves in the story is the product-market fit.",
      image: "articles/images/hidden-utility.jpg",
      image_alt: "Seven people in 1970s clothes stand in a wood-panelled studio around a large cut diamond on a velvet cushion, with a running track at dusk and rings of starlight visible through tall windows, and drafting tables to one side.",
      image_width: 1280,
      image_height: 720,
      html: [
        "<p>Most people believe that assets that derive their value from belief have no utility. Look more closely, though, and that is not correct. The utility of such an asset is how it makes its holder feel. That feeling comes from the art, culture, stories and videos around it, and the number of people who recognise themselves in those stories is its product-market fit.</p>",
        "<p>That is the argument of a new essay on this site's Explained page. Diamonds carry a story of lasting love, compressed into four words: a diamond is forever. Apple, in 1997, offered the feeling of being creative and of belonging among people who challenge the status quo. Nike's Just Do It turned athletic wear into a statement of personal defiance. In each case the feeling is what made the fit.</p>",
        "<p>The essay places SPX6900 in that company. Its art, memes and videos tell one story: the current financial system is broken, and people can choose to believe in something else. Holders do not hold it for cash flow. They hold it for what it says about them. As more people come to feel that the system is not working for them, more will see themselves in the story. That resonance is the product-market fit.</p>",
        "<p><a href=\"../../explained/#hidden-utility\">Read the full essay on the Explained page</a>.</p>"
      ].join(""),
    },
    {
      slug: "a-terminal-of-their-own",
      kicker: "Community",
      title: "An Aeon built a social network for Aeons",
      date: "2026-12-01",
      dek: "A holder who has spent a year building a members-only portal for SPX6900 added a full social feed last week, and paused his Monday Space to keep working on it.",
      image: "articles/images/a-terminal-of-their-own.jpg",
      image_alt: "A man in a sweater at an old beige computer in a wood-panelled den, surrounded by floating chat windows, small anime stickers and a campfire icon, under a starry sky with light rings.",
      image_width: 1280,
      image_height: 720,
      voices: ["MikeFlipthe500"],
      html: [
        "<p>On Friday, 27 November, <a href=\"https://x.com/MikeFlipthe500/status/2126295916327981378\">@MikeFlipthe500 posted</a> an update to the AeonTerminal, a web portal he has been building for SPX6900 holders. He co-hosts the weekly Mondaeon Space with @sebstrail. The main addition was what he called \"the first Aeon Social Media\": the Sistaeon App, with stories, posts, comments, friend requests, events, groups and profiles, \"everything like a real social media.\" By Tuesday morning the post had about 120 likes and 50 reposts, by X's counts.</p>",
        "<p>The same update listed Campfire, a voicemail box for when nobody is in the voice channel, four themes, \"Ink Tones\" that attach an emotion to a chat message, and reworked notifications. New accounts wait in an \"Antechamber\" until he approves them. He said he checks every sign-up himself, so that members are \"only verified Aeons\" and can share their thoughts \"more confidently.\" The <a href=\"https://www.aeonterminal.xyz/\">site</a> describes itself as a \"premium kawaii community portal for SPX6900,\" with chat, voice, missions and polls. How many people have joined has not been published.</p>",
        "<p>He wrote that he has worked on it every day for a year, unpaid, and pays the running costs himself. What he asks for in return is use and feedback. He calls it a safe place for the day bans and account deletions come back. \"After 1y+ of work almost all angles been covered,\" he <a href=\"https://x.com/MikeFlipthe500/status/2126389418395385910\">added</a> later on Friday.</p>",
        "<p>On Monday he <a href=\"https://x.com/MikeFlipthe500/status/2127455577076879717\">called off</a> that day's Mondaeon. @sebstrail was working, he said, and the planned topic was the terminal, which he is \"still working on.\" The Space is due back next Monday. Belief in SPX6900 is usually counted in purchases. This one is counted in hours.</p>"
      ].join(""),
    },
    {
      slug: "belief-is-the-asset",
      kicker: "Explained",
      title: "Belief Is the Asset",
      date: "2026-12-01",
      dek: "Value often rests on shared agreement, not on the object itself. A new essay argues that SPX6900 is a newer, more openly stated version of the same idea.",
      image: "articles/images/belief-as-an-asset-class.jpg",
      image_alt: "Six people in 1970s clothes stand in a marble museum hall, admiring stacked gold bars, a large diamond on a velvet pedestal and a framed portrait, with rings of light and sparkles floating above them.",
      image_width: 1280,
      image_height: 720,
      html: [
        "<p>Value is easy to mistake for a property of objects. Gold is heavy. Diamonds are hard. A painting hangs on a wall. Look more closely, though, and the price often comes from something less tangible: enough people have agreed that the thing matters, and they expect others to keep agreeing.</p>",
        "<p>That is the argument of a new essay on this site's Explained page. The Mona Lisa is not priceless because of the poplar and the paint. Gold's industrial uses do not explain its role as a store of worth. Diamonds became a symbol of commitment long before they were useful as abrasives. The same pattern shows up in luxury watches, rare sneakers and companies whose valuations run ahead of their cash flows. In each case the material is only part of the story. Shared conviction does the rest.</p>",
        "<p>The essay places SPX6900 in that company, with one difference: the belief is stated plainly. Its worth comes from the people who hold it, share it and build culture around it. It is a newer, more open form of a very old habit: a crowd agreeing that something is worth holding.</p>",
        "<p><a href=\"../../explained/#belief\">Read the full essay on the Explained page</a>.</p>"
      ].join(""),
    },
    {
      slug: "halfway-through-a-hundred-days",
      kicker: "Community",
      title: "Halfway through a hundred days of videos",
      date: "2026-11-30",
      dek: "An Aeon posting an SPX6900 video edit to Reddit every day for 100 days reached the halfway mark on Sunday, and marked it with two new videos made on a phone.",
      image: "articles/images/halfway-through-a-hundred-days.jpg",
      image_alt: "A young person in a patterned 1980s sweater edits video on a glowing phone on a sofa, surrounded by floating film frames and rings of light.",
      image_width: 1280,
      image_height: 720,
      voices: ["_czarcan_", "rootsie143", "MustStopMurad"],
      html: [
        "<p>On Sunday, 29 November, <a href=\"https://x.com/_czarcan_/status/2127059400540274766\">@_czarcan_</a> said they had reached the halfway mark of their \"100 day Reddit drops,\" a run of daily SPX6900 video edits posted to Reddit. The post came with a 50-second video and announced two new videos for the day. \"Thank you for the never-ending stream of inspiration and motivation,\" it told fellow Aeons. By early Monday it had about 140 likes and 47 reposts, by X's counts.</p>",
        "<p>The plan was shorter at first. Asked in a reply whether it had not been 90 days to begin with, @_czarcan_ <a href=\"https://x.com/_czarcan_/status/2127070635838882024\">answered</a>: \"It was. STPC convinced me to make it a round 100.\" In <a href=\"https://x.com/_czarcan_/status/2127073132825440577\">other posts</a> that morning, @_czarcan_ said the edits are made on a phone with the free version of CapCut, usually blending two or three songs, and that the free version will not export a clip whose audio runs past 60 seconds. \"I'm still stuck on the phone until after Miami Art Basel,\" <a href=\"https://x.com/_czarcan_/status/2127085893018157315\">one post</a> added.</p>",
        "<p>About 20 minutes before the announcement, @_czarcan_ <a href=\"https://x.com/_czarcan_/status/2127053808345952667\">posted a one-minute edit</a> set to three lines that had been going round since Saturday, when <a href=\"https://x.com/rootsie143/status/2126745636028428483\">@rootsie143</a> posted them: \"My success is incomplete if it does not create the conditions for others to succeed. The inheritance must belong to us all. Flip the stock market.\" Several other accounts have posted their own edits with the same words. @MustStopMurad reposted both @rootsie143's post and the halfway announcement.</p>",
        "<p>This page has not checked the Reddit posts themselves, and @_czarcan_ did not say which subreddit they go to.</p>"
      ].join(""),
    },
    {
      slug: "london-aeons-met-in-the-rain",
      kicker: "Community",
      title: "London Aeons met in the rain",
      date: "2026-11-29",
      dek: "The London chapter gathered over the weekend for calisthenics and a sauna. The host later posted a recap from a wet outdoor gym, and promised stickers next time.",
      image: "articles/images/london-aeons-met-in-the-rain-v2.jpg",
      image_alt: "Three young men in 1970s gym clothes at a rainy outdoor gym, with a red London bus in the background.",
      image_width: 1280,
      image_height: 720,
      voices: ["sebstrail"],
      html: [
        "<p>On Friday, 27 November, <a href=\"https://x.com/sebstrail/status/2126340580967883239\">@sebstrail</a>, who hosts the weekly Monday SPX6900 Space known as Mondaeon, invited people to a London chapter meetup the next day. \"Callisthenics and sauna,\" he wrote, asking anyone who wanted to join to send him a direct message. By Sunday evening the post had about 85 likes and 16 reposts, by X's own counts.</p>",
        "<p>On Sunday afternoon he <a href=\"https://x.com/sebstrail/status/2127150824988311755\">posted a recap</a> of the weekend gathering, with a short video. The session, he said, was calisthenics and a sauna with @ReubeneoX, plus \"PLOG life and playtime.\" It was raining. \"We'll cover this outdoor gym in stickers next time,\" he added, and invited London Aeons to come to the next one. As of Sunday evening that post had about 55 likes and 12 reposts.</p>",
        "<p>He did not say how many people came, or name the gym. This page does not either. The official @spx6900 account did not post about the gathering.</p>"
      ].join(""),
    },
    {
      slug: "thanksgiving-on-the-timeline",
      kicker: "Community",
      title: "Thanksgiving on the timeline, and a poll on how much is in",
      date: "2026-11-27",
      dek: "American Aeons spent the holiday posting thanks to one another. A small poll that closed the same day suggested many hold little else.",
      image: "articles/images/thanksgiving-on-the-timeline.jpg",
      image_alt: "A 1970s family at a Thanksgiving table under a starry sky, with an old computer showing a poll chart.",
      image_width: 1280,
      image_height: 720,
      voices: ["spxaeon", "MustStopMurad", "Insight_Voyager"],
      html: [
        "<p>Thursday, 26 November, was Thanksgiving in the United States, and the SPX6900 corner of X marked it in its usual register. At about 10:10 a.m. Mountain time <a href=\"https://x.com/spxaeon/status/2126001237867073852\">@spxaeon posted</a> an \"SPX6900 Thanksgiving challenge\": \"Name 10 Aeons ur thankful for.\" The account listed ten handles \"in NO ORDER,\" adding that it could list 6,900. By Friday morning the post had about 100 likes, 22 reposts and 11 replies, by X's own counts. Others posted holiday greetings alongside their daily purchase streaks.</p>",
        "<p>@MustStopMurad, the token's best-known advocate, kept to his theme of patience. \"Slow and Steady always wins. Peaceful Life Over Greed,\" he <a href=\"https://x.com/MustStopMurad/status/2125950204452950505\">wrote</a> early on Thursday. A later <a href=\"https://x.com/MustStopMurad/status/2126031911713964534\">post</a>, claiming that what holders are doing \"is going to set us up for life,\" drew about 680 likes and 36,000 views. That is his claim, not a forecast this site makes.</p>",
        "<p>The same morning a three-day <a href=\"https://x.com/Insight_Voyager/status/2124794720916578382\">poll</a> by @Insight_Voyager closed. It asked SPX holders what share of their crypto holdings the token makes up. Of 106 votes, 79 chose \"&gt; 69%,\" 13 chose 30 to 69 per cent, eight chose 10 to 30 per cent and six chose under 10 per cent. The account <a href=\"https://x.com/Insight_Voyager/status/2126130406697402522\">summed it up</a> on Thursday evening: 74.5 per cent of respondents are \"essentially full ported.\"</p>",
        "<p>An X poll is self-selected and anonymous, and 106 votes is a small sample. It says something about who answers polls on SPX6900 accounts, and little about holders at large.</p>"
      ].join(""),
    },
    {
      slug: "wallstreetbets-believe-in-something",
      kicker: "Community",
      title: "WallStreetBets posted three words. Aeons answered",
      date: "2026-11-26",
      dek: "Late on Wednesday the @wallstreetbets account posted “believe in something” with no further comment. SPX6900 holders took it as theirs.",
      image: "articles/images/wallstreetbets-believe-in-something.jpg",
      image_alt: "A group of young adults in 1970s clothes gather around a bulletin board in a wood-panelled office at night, with a starry sky and city lights outside the window.",
      image_width: 1280,
      image_height: 720,
      voices: ["wallstreetbets", "Ricky8868718823", "Avistar05_", "IndoCrypto_J", "TracerVibe"],
      html: [
        "<p>At 11:30 p.m. Mountain time on Wednesday, 25 November, the @wallstreetbets account on X, which has about 2.15 million followers, <a href=\"https://x.com/wallstreetbets/status/2125839470838825430\">posted</a> three words: \"believe in something.\" There was no image, link or tag. By Thursday morning the post had drawn about 600 likes, 42 reposts and 193 replies, and roughly 44,000 views, according to X's own counts.</p>",
        "<p>The phrase is half of the line SPX6900 holders have used for years, \"stop trading and believe in something.\" The account did not mention SPX6900, and whether the post was a nod to the token or a coincidence of wording has not been said. Its replies made up their own minds. <a href=\"https://x.com/Ricky8868718823/status/2125882156014821580\">@Ricky8868718823 wrote</a>: \"Stop trading Believe in something @MustStopMurad said @spx6900.\" <a href=\"https://x.com/Avistar05_/status/2125909908038308230\">@Avistar05_ replied</a> \"SPX CODED,\" and <a href=\"https://x.com/IndoCrypto_J/status/2125895294026186875\">@IndoCrypto_J</a> offered: \"Something is #SPX6900.\" At least ten replies named the token outright.</p>",
        "<p>Others quoted it rather than replied. <a href=\"https://x.com/TracerVibe/status/2125893353682153830\">@TracerVibe wrote</a> that \"those who use the SPX6900 slogan clearly believe in SPX6900,\" adding: \"thank you very much, we are thrilled.\" The same account had spent the evening posting crypto headlines, among them a <a href=\"https://x.com/wallstreetbets/status/2125747642164719840\">\"we're so back\"</a> over a bitcoin price alert. As of Thursday morning it had not followed the three words up.</p>"
      ].join(""),
    },
    {
      slug: "restraint-on-a-bad-day",
      kicker: "Community",
      title: "Ansem’s wallet was drained. The advice was restraint",
      date: "2026-11-25",
      dek: "A wallet tied to the trader behind $ANSEM was drained on Tuesday. Prominent SPX6900 voices asked the crowd not to gloat.",
      image: "articles/images/restraint-on-a-bad-day.jpg",
      image_alt: "Five people in 1970s clothes stand solemnly around a living-room table, a closed leather wallet and an untouched glass of water in the centre, rain streaking the window behind them.",
      image_width: 1280,
      image_height: 720,
      voices: ["blknoiz06", "BullpenFi", "1d34h4z4rd", "6400more", "MustStopMurad", "matuaxbt", "realthigh"],
      html: [
        "<p>Early on Tuesday, 24 November, the trader @blknoiz06, known as Ansem, <a href=\"https://x.com/blknoiz06/status/2125182437063790806\">posted</a> that his \"pump wallet is hacked.\" He said he believed someone had got into his Bullpen profile, where a Solana private key had been imported. Later that morning <a href=\"https://x.com/BullpenFi/status/2125267130870272331\">@BullpenFi said</a> it had found unauthorized transfers involving 18 to 19 accounts opened during its early beta, between April and June 2024, his among them. By the evening the company <a href=\"https://x.com/BullpenFi/status/2125426084036657343\">said</a> it was working with the FBI and other authorities to trace and freeze the funds. Who was behind it had not been made public.</p>",
        "<p>Ansem's name is attached to $ANSEM, a Solana memecoin. In the week before, some SPX6900 posters had <a href=\"https://x.com/Yannick472699/status/2125188017765621887\">held it up as a contrast</a> to their own token. On Tuesday the louder response from the same crowd was a request to stop. @1d34h4z4rd <a href=\"https://x.com/1d34h4z4rd/status/2125243952534360557\">quoted Proverbs 24:17</a>, \"Do not rejoice when your enemies fall,\" and called grave dancing \"an ersatz victory.\" Replying, <a href=\"https://x.com/6400more/status/2125250981143146535\">@6400more wrote</a> that \"Ansem holders are in a lot of pain and we should open our hearts to them,\" and signed off: \"Be kind aeons.\" Shortly after, <a href=\"https://x.com/MustStopMurad/status/2125275928838205744\">@MustStopMurad posted</a>: \"We don't need to attack others while they are down. We just need to persist with our own cause.\" He named no one.</p>",
        "<p>Not everyone took the note. @matuaxbt <a href=\"https://x.com/matuaxbt/status/2125302788267864464\">objected</a> to Murad \"making Ansem a victim.\" Others treated the day as a recruiting opportunity: <a href=\"https://x.com/realthigh/status/2125235380106809687\">@realthigh told</a> the token's holders, \"you have a home at spx6900.\" Bullpen says the incident is still under investigation.</p>"
      ].join(""),
    },
    {
      slug: "they-call-themselves-aeons",
      kicker: "The word",
      title: "They call themselves Aeons",
      date: "2026-11-24",
      dek: "The name arrived with a secret NFT mint in November 2023. Community pages say it means eternity. The dictionary, and the paper trail, are a little more complicated.",
      image: "articles/images/they-call-themselves-aeons.jpg",
      image_alt: "Six people in 1970s clothes stand together on a grassy hillside at dusk, looking up at rings of starlight in a vast night sky.",
      image_width: 1280,
      image_height: 720,
      html: [
        "<p>People who hold SPX6900, or who want to be counted among them, call themselves Aeons. The project site uses the word the same way. So do the Sunday Spaces, the meetups, and the greetings at the end of posts. It is the crowd's name for itself. How it got there is less settled than the name is now.</p>",
        "<p>In ordinary English, an aeon is a very long age. The spelling is the Commonwealth one; Americans usually write eon. Dictionaries trace it through Latin aeon to the Greek αἰών (aiōn), a word that started as a lifetime and came to mean an age, an era, or eternity. A community about page at <a href=\"https://www.aeons6900.com/about\">aeons6900.com</a> puts it more simply, and a little short of that path: Aeon, it says, is \"the name people give to those holding SPX token, it means eternity in ancient latin.\" Latin did borrow the word, and Late Latin used it for age and eternity. The root is Greek. The same dictionaries also record a <a href=\"https://en.wiktionary.org/wiki/aeon\">Gnostic sense</a>, a spirit being emanating from the Godhead. No official post or project page cited here uses that meaning as the source of this name.</p>",
        "<p>What the public record does show is a date. On 16 November 2023, the official <a href=\"https://x.com/spx6900/status/1724966774179823722\">@spx6900 account presented</a> \"our first secret project reveal: Project Aeon,\" a collection of 3,333 pieces: 1,111 free mints, 1,111 discount mints, and 1,111 public, the first two limited to a snapshot. A community timeline on that same about page dates the launch to 15 November, which lines up with the same evening in North America. A few hours later the official account said the collection had <a href=\"https://x.com/spx6900/status/1725002808917639449\">minted out</a>. The lore written around those tokens is science fiction, not scripture: a fictional \"quantum glitch\" at SPX6900 Labs that sparked 3,333 beings \"neither of this world nor wholly apart from it,\" as the <a href=\"https://www.aeons6900.com/aeons\">collection's story</a> tells it. The official <a href=\"https://www.spx6900.com/links\">links page</a> calls them \"3,333 divine beings.\" The <a href=\"https://www.spx6900.com/commandment/8\">commandments page</a> later describes aeons as \"our custom on-chain identities,\" the line of mascots after Marie Rose.</p>",
        "<p>Who chose the word is not a matter of a single signed claim. A later official post, in July 2026, called the collection \"<a href=\"https://x.com/spx6900/status/2075586069630955541\">a community-driven secret project under the creative direction of @PankoPunk</a>, delivered in November 2023 to provide a visual identity to SPX6900.\" On the night it minted out, the same official account thanked @baka_console and asked people to reply \"Thank You Denko!\" Those are credits for the work. They are not, on their own, a statement of who first said the holders should be called Aeons. A search of public posts from the token's August 2023 launch until the mint did not turn up the word being used as a name for the crowd. That does not prove nobody said it in a chat or a Space. It does mean the paper trail on X starts with the collection.</p>",
        "<p>The jump from token to people was quick. By late December 2023 the official account was addressing the crowd in the singular, as if the word were already a greeting: \"<a href=\"https://x.com/spx6900/status/1740053386576425402\">buckle up, aeon</a>.\" \"ily aeon\" and \"ily aeons,\" a shorthand for \"I love you,\" show up in community posts <a href=\"https://x.com/wildmayonnaise/status/1728871138527445500\">within days of the mint</a>. A later <a href=\"https://www.reddit.com/r/spx6900/comments/1o2b69r/spx6900_slang_explanation_for_newcomers_wip/\">Reddit glossary</a> treats Aeon as both a devoted member and a holder of one of the 3,333 tokens, and lists \"Ilyaeon\" as the same affection written as one word. The two senses were not kept apart. The picture became a profile. The profile became a person.</p>",
        "<p>The rest of the vocabulary hung off that name. Cognisphere, on the community about page, is \"the shared consciousness where Aeons Plug themselves to form One Unique Entity.\" The official <a href=\"https://www.spx6900.com/about\">about page</a> puts it in the project's own voice: \"The risk averse are rejected by Lumina at Cognisphere's Gate, we march with full conviction.\" By early 2024 the official account was telling people to <a href=\"https://x.com/spx6900/status/1767222879714672722\">enter the cognisphere</a>, and the <a href=\"https://x.com/ProjectAeon3333/status/1767217893375189431\">Project Aeon account</a> used the same line to open a Discord. A poetic style of self-description, \"Aeon of the SPX6900 Cognisphere,\" is still in circulation. Event names followed the root: Mondaeon for a regular Monday call, CarolinAeon for a gathering in South Carolina. Persist forever, a slogan the official <a href=\"https://www.spx6900.com/commandment\">commandments page</a> traces to a remark by RaoulGMI, is tied on the community about page to the idea that Aeons already means eternity. Those are two accounts of the same phrase. They can sit beside each other.</p>",
        "<p>Flip the stock market is the mission the name is supposed to outlast. The word does two jobs at once, which is probably why it stuck. It is a character you can put on, and a claim that you mean to stay for a long time. Whether that is a lifetime, an age, or eternity depends on which page you are reading. This is a retelling for a community site. It is not an offer, and nothing here is a reason to buy a token or a picture of one.</p>"
      ].join("")
    },
    {
      slug: "volleyball-practice-vol-24",
      kicker: "The room",
      title: "Volleyball practice, volume 24",
      date: "2026-11-24",
      dek: "Sunday’s recurring SPX6900 Space went ahead as scheduled. A recording of Murad’s monologue followed.",
      image: "articles/images/volleyball-practice-vol-24.jpg",
      image_alt: "A mixed group in 1970s gym and casual clothes sits and stands in a circle on a wooden school gymnasium court, listening to a speaker with a microphone, a leather volleyball on the floor.",
      image_width: 1280,
      image_height: 720,
      voices: ["MustStopMurad", "KennyCrypto6900", "cryptonut100", "leongaban"],
      html: [
        "<p>On Sunday, 22 November, <a href=\"https://x.com/MustStopMurad/status/2124578901154218041\">@MustStopMurad</a> posted the live link for a recurring X Space the community calls Volleyball Practice. This one was volume 24. He had <a href=\"https://x.com/MustStopMurad/status/2124307459695075399\">flagged it the night before</a> as \"Why Tokenized Movements are the Future of Crypto,\" set for 2 p.m. Eastern, 7 p.m. UTC, on 22 November.</p>",
        "<p><a href=\"https://x.com/KennyCrypto6900/status/2124591690413465796\">@KennyCrypto6900</a>, writing while the Space was on, said there were \"hundreds of aeons\" in the room \"at the stone cold bottom.\" That headcount has not been confirmed by the host, and X’s own attendance figures were not public after the fact. <a href=\"https://x.com/cryptonut100/status/2124665218592833835\">@cryptonut100</a>, who had earlier pointed people to an 11 a.m. Pacific start, later wrote that the token \"doesn’t get its legitimacy from Wall Street, the media, or anyone’s permission,\" but from \"regular people deciding together to treat it like it’s real.\" That is one listener’s reading, not a finding.</p>",
        "<p>After the Space ended, <a href=\"https://x.com/leongaban/status/2124667556762128813\">@leongaban</a> posted a recording of Murad’s monologue from the session, and a copy on <a href=\"https://www.youtube.com/watch?v=AllgBzun6ow\">YouTube</a> under the title \"Murad on SPX 6900 - Sunday’s SPX Volley ball space.\" The official @spx6900 account did not post about the gathering. Nothing said in the room is advice from this page.</p>"
      ].join("")
    },
    {
      slug: "origin-story",
      kicker: "Cover",
      title: "How SPX6900 started",
      date: "2026-11-23",
      dek: "A fair launch on Ethereum in August 2023, a crew that left, and a crowd that kept believing until it had a name.",
      image: "articles/images/origin-story.jpg",
      image_alt: "A group of people in 1970s clothes stand together on a wooden lakeside pier at sunset, looking up at a shaft of light in a starry sky, with a small boat on the water in the distance.",
      image_width: 1280,
      image_height: 720,
      html: [
        "<p>In August 2023 a token named SPX6900 showed up on Ethereum. The launch the project still describes was a fair launch. Liquidity was locked for 69 years, out to 2092, and then the people who started it left. The about page on spx6900.com uses one word for that status: vanished. The contract was renounced. A slice of the supply was burned. What remained was the ticker, and whoever felt like repeating it.</p>",
        "<p>The name is a pun with a ruler in it. SPX is the ticker people already use for the S&amp;P 500. 6900 is a bigger number than 500, and 69 is the number the internet will not leave alone. Put them together and the inequality writes itself: 6900 beats 500. The token does not hold those five hundred companies, track that index, or answer to S&amp;P Dow Jones Indices. The project site says so. It also says the token has no intrinsic value and no expected financial return.</p>",
        "<p>The supply figures on that page are round on purpose. One billion tokens at the maximum. Burned: 69,006,909, which is 6.90 percent. Circulating: 930,993,091. Holders took what was left and gave themselves a name. Aeons. There is no company to write to. The posters, the meetups, and the timelines are the institution.</p>",
        "<p>Two sentences did most of the recruiting. Stop trading and believe in something. Flip the stock market. By early 2025 they were traveling as a pair, on avatars and on the front door of the project site. The crowd’s target, said with a straight face, is 69 trillion dollars. Anything between here and there they call weather. The only question they allow is whether the stock market has been flipped. The answer they stamp is still no. There is no chart.</p>",
        "<p>Home is still the Ethereum contract. The project site lists bridged copies on Solana, Base, BNB Chain, and Sui, and it warns that a bridge can fail on its own even when the story does not. Later, a public advocate named Murad, @MustStopMurad, started telling the story in long interviews: a belief system, a movement coin, a thesis with a pile of reasons. He is not the vanished launcher. He showed up after the crew was already gone and argued that the belief was the product.</p>",
        "<p>This is a retelling for a community site. It is not an offer, not a forecast, and not a reason to buy anything. Confirm the contracts on spx6900.com before you trust a token with this name. Copycats reuse it.</p>"
      ].join("")
    },
    {
      slug: "murad-showed-up-later",
      kicker: "The record",
      title: "Murad did not launch it",
      date: "2026-11-20",
      dek: "The interviews on this site are from the advocate who showed up later, not from the crew that vanished.",
      image: "articles/images/murad-showed-up-later.jpg",
      image_alt: "Two men in 1970s shirts sit across a wooden table with vintage microphones in a dim studio, with an empty office and vacant chairs visible through the doorway behind them.",
      image_width: 1280,
      image_height: 720,
      html: [
        "<p>Search the name Murad next to SPX6900 and the interviews arrive first. That is recent history. The token’s own timeline starts in August 2023, with a fair launch and a crew the project site now calls vanished. Murad, @MustStopMurad, is a later public voice. He argues the case on other people’s shows. He did not renounce the contract, lock the liquidity, or burn the supply.</p>",
        "<p>The videos filed here are those conversations: NGMI, The Block, Southern Fried Chad, and threadguy. They are worth hearing if you want the case in his words. They are not the founding documents, and nothing said in them is advice from this page. The line he repeats, stop trading and believe in something, was already the crowd’s line.</p>",
        "<p>If a clip names a price, treat it as weather. The stamp on the front of this site is still no.</p>"
      ].join("")
    },
    {
      slug: "two-sentences",
      kicker: "The lines",
      title: "Two sentences did the recruiting",
      date: "2026-11-16",
      dek: "Stop trading and believe in something. Flip the stock market. By early 2025 the pair was doing the work.",
      image: "articles/images/two-sentences.jpg",
      image_alt: "A calm group in 1970s clothes stands in an open doorway looking out at a spiral of stars in a night sky, while a crowded trading floor throws papers in the air behind them.",
      image_width: 1280,
      image_height: 720,
      html: [
        "<p>Most of what outsiders can repeat about SPX6900 fits in two lines. Stop trading and believe in something. Flip the stock market. They showed up together in public posts by early 2025, then on avatars, merch, and the front of spx6900.com.</p>",
        "<p>The first line is a refusal of the usual routine: the next ticker, the next chart, the next hour. The second line is the goal they say with a straight face. Together they are the recruiting poster. The rest of the lore hangs off them.</p>",
        "<p>Neither line is a promise of a return. They are the belief, said often enough that a crowd started answering to it.</p>"
      ].join("")
    },
    {
      slug: "ethereum-is-home",
      kicker: "The contracts",
      title: "Ethereum is still home",
      date: "2026-11-09",
      dek: "Copies on Solana, Base, BNB Chain, and Sui are bridges. A bridge can fail on its own.",
      image: "articles/images/ethereum-is-home.jpg",
      image_alt: "A warmly lit brick house at dusk, with people standing on the porch, wooden footbridges crossing a stream in the foreground, and a starry twilight sky above the house.",
      image_width: 1280,
      image_height: 720,
      html: [
        "<p>The token people mean when they say SPX6900 started on Ethereum. The project site also lists copies on Solana, Base, BNB Chain, and Sui. Those are bridged. The site’s own warning is that a bridge can fail even when the story does not.</p>",
        "<p>The comfortable contract, in the project’s words, is the Ethereum one. The five addresses, and the supply figures printed beside them, are on the Explained page here and on spx6900.com. Compare them there. The name gets reused by copycats.</p>",
        "<p>This is a map, not a reason to buy. Money put into the token can go to zero.</p>"
      ].join("")
    }
  ],
  memes: [
    {
      src: "wall/2026-12-15-flip-it-together.jpg",
      date: "2026-12-15",
      width: 1000,
      height: 978,
      alt: "A grainy digital painting of a young woman with half-white, half-black hair, gold cross-stitch clips in her hair, wearing a black T-shirt against a dark red background. She reaches one open hand towards the viewer. White text across the middle reads: “let’s flip the stock market together”.",
      caption: "An open hand and a plain offer. The target needs company.",
      credit: "Post on X · @maddox00000",
      href: "https://x.com/maddox00000/status/2132535666344902856"
    },
    {
      src: "wall/2026-12-14-lisbon-sticker.jpg",
      date: "2026-12-14",
      width: 1000,
      height: 1778,
      alt: "A grey metal gas meter box on a weathered wall in Lisbon, embossed and labelled “GÁS”. A yellow sticker reading “SPX6900” in large black letters, with smaller text including “Open this bag if the system is getting to you”, is stuck across the door below a sticker of a smiling cap tagged @CAP_SCRAP.",
      caption: "A Lisbon gas box, labelled twice: once for the utility, once for the belief.",
      credit: "Post on X · @AeonReborn",
      href: "https://x.com/AeonReborn/status/2131736266962317597"
    },
    {
      src: "wall/2026-12-11-believers-curve.jpg",
      date: "2026-12-11",
      width: 1000,
      height: 1295,
      alt: "A black chart with four labelled lines. Green “Believers” runs flat, then curves sharply upward to the top of the frame. “Investors” rises gently, “Traders” slopes slightly down, and red “Gamblers” plunges off the bottom. A dashed vertical line marked “We are here” sits just before the believers’ curve turns up.",
      caption: "Four strategies, one chart. Only the patient line leaves the page.",
      credit: "Post on X · @prabhuiitdhn",
      href: "https://x.com/prabhuiitdhn/status/2131097752486764911"
    },
    {
      src: "wall/2026-12-10-look-into-spx6900.jpg",
      date: "2026-12-10",
      width: 1280,
      height: 427,
      alt: "A red and black banner headlined “Flip the Stock Market” over a close-up of an eye. Below it: a red-tinted portrait of a woman framed by the words “Persist” and “Forever”, a square target marked “69T”, the lines “Open your eyes”, “The system is broken” and “Join the movement”, the words “Look into SPX6900”, and the SPX6900 logo.",
      caption: "A recruitment poster in three steps, with a 69 trillion target in the middle.",
      credit: "Post on X · @MustStopMurad",
      href: "https://x.com/MustStopMurad/status/2130758279760658648"
    },
    {
      src: "wall/2026-12-09-growth.jpg",
      date: "2026-12-09",
      width: 1280,
      height: 1280,
      alt: "A four-panel meme titled “Growth” showing close-ups of one anime eye. Panel one, in dark grey with tears of blood, swears at the future and says “I need my bags now.” Panel two, a calm violet eye: “I’ll keep playing even tho I know it’s rigged.” Panel three, a single tear of blood: “The rigged game survives on participation.” Panel four, faded to white with the SPX6900 logo: “I’ll build wealth by refusing the game that exploits everyone.”",
      caption: "Four stages of investor development. The last one involves declining to trade at all.",
      credit: "Post on X · @Matthew_C_Beck",
      href: "https://x.com/Matthew_C_Beck/status/2130499660452429932"
    },
    {
      src: "wall/2026-12-08-royal-flush.jpg",
      date: "2026-12-08",
      width: 959,
      height: 638,
      alt: "A hand lifts the corner of five playing cards on a green felt table, revealing hearts that spell out SPX, 6, 9, 0, 0, with a small picture of a blonde anime girl on the last card.",
      caption: "A peek at the hole cards. The holder has already decided how this hand ends.",
      credit: "Post on X · @Kinger362458",
      href: "https://x.com/Kinger362458/status/2129914823659925743"
    },
    {
      src: "wall/2026-12-07-why-do-you-persist.jpg",
      date: "2026-12-07",
      width: 538,
      height: 465,
      alt: "A two-panel still from The Matrix Revolutions in the rain. Top: Agent Smith shouts, captioned “Why, Mr. Cryptomer, why? Why do you persist?” Bottom: Neo, soaked and calm, answers, captioned “Because I choose to.”",
      caption: "Asked to justify the position, the holder cites neither price nor chart. Conviction, it turns out, is a choice.",
      credit: "Post on X · @Crypt0mer",
      href: "https://x.com/Crypt0mer/status/2129112180436197769"
    },
    {
      src: "wall/2026-12-04-billboard-truck.jpg",
      date: "2026-12-04",
      width: 1024,
      height: 768,
      alt: "A box truck parked on a city street carrying two large LED screens: one shows Warren Buffett eating an orange ice lolly beside the SPX6900 logo, the other a pink-haired anime girl holding an SPX6900 coin next to scrolling text that reads “Every dream you had was squandered by corporate guidance. Bid the protest, flip the stock market.” A white SUV is parked in front.",
      caption: "Out-of-home advertising, SPX6900 edition. The message moves; the thesis stays parked.",
      credit: "Post on X · @1watchoholics",
      href: "https://x.com/1watchoholics/status/2128551146604396730"
    },
    {
      src: "wall/2026-12-03-believers-on-the-map.jpg",
      date: "2026-12-03",
      width: 1400,
      height: 652,
      alt: "A satellite map of North America, the Atlantic and Europe crowded with hundreds of small profile pictures and usernames of SPX6900 holders, many tagged SPX6900, with a large translucent gold SPX6900 coin laid over the middle of the ocean.",
      caption: "A census by avatar. Both shores are filling up; the supply is not.",
      credit: "Post on X · @INGE__X__",
      href: "https://x.com/INGE__X__/status/2128031589279895614"
    },
    {
      src: "wall/2026-12-02-peaceful-life.jpg",
      date: "2026-12-02",
      width: 900,
      height: 900,
      alt: "A smiling blonde anime girl on a sunny palm-lined beach holds up a gold SPX6900 coin beside a small cream puppy, framed by shattered glass that opens onto a dark backdrop of red falling candlestick charts. Bold white text below reads: Peaceful life over greed.",
      caption: "Through the broken screen, the beach. The red candles stay behind the glass.",
      credit: "Post on X · @1d34h4z4rd",
      href: "https://x.com/1d34h4z4rd/status/2127804527382565301"
    },
    {
      src: "wall/2026-12-01-crystal-hands.jpg",
      date: "2026-12-01",
      width: 1080,
      height: 863,
      alt: "A translucent crystal hand, scattered with small diamond shards, holds up a glossy gold SPX6900 coin against a plain white background.",
      caption: "Diamond hands, rendered literally. The coin stays put.",
      credit: "Post on X · @MrrAnderson11",
      href: "https://x.com/MrrAnderson11/status/2127340824006402065"
    },
    {
      src: "wall/2026-11-29-protect-tiny.jpg",
      date: "2026-11-30",
      width: 1280,
      height: 1262,
      alt: "Two anime girls, one in glasses and one in a green visor, cup their hands beneath a glowing gold SPX6900 coin on an orange background, with the words Protect Tiny above and Tiny Coin below.",
      caption: "Small coin, big protection detail.",
      credit: "Post on X · @1d34h4z4rd",
      href: "https://x.com/1d34h4z4rd/status/2126993618892103688"
    },
    {
      src: "wall/2026-11-28-wall-street.jpg",
      width: 1792,
      height: 1792,
      alt: "A collage of Wall Street traders clutching their faces beneath a cracked WALL ST sign, a green bull and falling tickers. A large SPX6900 coin sits at the top, with the words Flip the Stock Market in green, and a board showing the S&P 500 down and SPX6900 up 69,000 per cent.",
      caption: "The floor, mid-panic. The only green on the board is SPX6900.",
      credit: "Post on X · @Yannick472699",
      href: "https://x.com/Yannick472699/status/2126564509691351288"
    },
    {
      src: "wall/2026-11-27-sp6900-daydream.jpg",
      width: 811,
      height: 825,
      alt: "A young woman in a navy top sits cross-legged with her eyes closed against a blue sky, as glowing rings stamped with SPX6900 ripple from her head toward a dreamlike forest scene with two anime figures on a wooden bridge. A chrome S&P 6900 logo sits in the corner.",
      caption: "Meditation, with a ticker. The vision arrives in concentric rings.",
      credit: "Post on X · @spxaeon",
      href: "https://x.com/spxaeon/status/2126001237867073852"
    },
    {
      src: "wall/2026-11-25-flip-the-stock-market-cap.jpg",
      width: 904,
      height: 1200,
      alt: "A young woman with a dark shag haircut and a black leather jacket stands on an escalator, wearing a faded grey and blue baseball cap embroidered with the words: All I want is to flip the stock market.",
      caption: "The ambition, stitched on a cap. Modest headwear, immodest goal.",
      credit: "Post on X · @rootsie143",
      href: "https://x.com/rootsie143/status/2125654813430169857"
    },
    {
      src: "wall/2026-11-24-flip-the-stock-market-poster.jpg",
      width: 960,
      height: 1200,
      alt: "An anime-style illustration of a long-haired blonde elf with a cross painted on her cheek, seated on a stool beside a small winged figure holding an SPX6900 coin. Text reads: be delusional enough to believe that it's possible, be disciplined enough to prove yourself right. SPX6900, flip the stock market.",
      caption: "Delusion first, discipline second. The poster asks for both.",
      credit: "Post on X · @MustStopMurad",
      href: "https://x.com/MustStopMurad/status/2125323275823915420"
    },
    {
      src: "wall/2026-11-24-spiritual-gold.jpg",
      width: 956,
      height: 1205,
      alt: "A three-row graphic: a gold coin labeled Physical Gold (Backed by Physics), the Bitcoin logo labeled Digital Gold (Backed by Math), and an SPX6900 coin labeled Spiritual Gold (Backed by Belief).",
      caption: "Three kinds of gold. The last is SPX6900, backed by belief.",
      credit: "Post on X · @matuaxbt",
      href: "https://x.com/matuaxbt/status/2125361383726608473"
    },
    {
      src: "wall/2026-11-23-painting-the-wall.jpg",
      width: 2048,
      height: 1150,
      alt: "A man in a backwards cap and tank top rolls teal paint onto a wall, captioned Me in November 2026 instead of buying SPX6900 at $0.25.",
      caption: "The regret trade. A fresh coat of paint where a position should have been.",
      credit: "Post on X · @ChandlerCharts",
      href: "https://x.com/ChandlerCharts/status/2124911722431680991"
    },
    {
      src: "wall/stop-trading.jpg",
      width: 960,
      height: 989,
      alt: "Concentric arrows around an SPX6900 coin: DCA, hold, chill, shill, stop trading, believe in something, persist forever, flip the stock market.",
      caption: "The loop. Stop trading on the inside, flip the stock market on the outside.",
      credit: "Post on X · @spx6900",
      href: "https://x.com/spx6900/status/1890781118124949944"
    },
    {
      src: "wall/no-chart.jpg",
      width: 840,
      height: 520,
      alt: "A dark empty chart with green text reading We are here and an arrow pointing at a single dot.",
      caption: "Murad’s chart. One dot, and the rest of the grid left blank.",
      credit: "Post on X · @MustStopMurad",
      href: "https://x.com/MustStopMurad/status/1851221015289799104"
    },
    {
      src: "wall/nobody.jpg",
      width: 1179,
      height: 1597,
      alt: "A pixel-art portrait captioned I am truly only interested in flipping the stock market.",
      caption: "Nobody asked. The official account answered anyway.",
      credit: "Post on X · @spx6900",
      href: "https://x.com/spx6900/status/2091625350920830980"
    },
    {
      src: "wall/binance.jpg",
      width: 1170,
      height: 1131,
      alt: "A two-panel meme. Top, a remote pointed at a football game, labeled Others on Sunday. Bottom, a figure in a church pew under an SPX6900 logo, labeled Me on Sunday.",
      caption: "Sunday, in the reply the official account sent Binance.",
      credit: "Post on X · @spx6900",
      href: "https://x.com/spx6900/status/1873346400764985513"
    }
  ],
  videos: [
    {
      x: "https://x.com/Azurik27/status/2132648843695239309",
      poster: "videos/posters/2026-12-14-bitcoin-pins-warren-buffett-then-a-leap-of-faith.jpg",
      date: "2026-12-15",
      width: 1056,
      height: 836,
      title: "Bitcoin pins Warren Buffett, then a leap of faith",
      note: "Azurik, 14 December 2026. About eight seconds. A wrestling edit in which a Bitcoin-headed fighter pins a Warren Buffett figure labelled “Standard & Poor’s 500”, before a wrestler leaps from the top of a steel cage towards a crowd captioned “Crypto Twitter”.",
      credit: "Post on X · @Azurik27"
    },
    {
      x: "https://x.com/MustStopMurad/status/2132170520493785471",
      poster: "videos/posters/2026-12-13-six-nine-believers-aint-no-chart.jpg",
      date: "2026-12-14",
      width: 1200,
      height: 675,
      title: "Six-nine believers, set to a song",
      note: "Murad, 13 December 2026. About two and a half minutes. An anime-styled music-video edit credited to @arcane_vault, set to an auto-tuned track whose lyrics run as subtitles (“I believe in somethin’”, “six-nine believers ain’t no chart”), closing on a glitching “Flip the stock market” card.",
      credit: "Post on X · @MustStopMurad"
    },
    {
      x: "https://x.com/MustStopMurad/status/2131123954639376464",
      poster: "videos/posters/2026-12-10-murads-supercycle-speech-recut-as-a-manifesto.jpg",
      date: "2026-12-11",
      width: 1200,
      height: 675,
      title: "Murad’s supercycle speech, recut as a manifesto",
      note: "Murad, 10 December 2026. About a minute and forty seconds. An edit by @STPC_Pro that sets lines from his TOKEN2049 talk against film and anime clips and street footage of SPX6900 holders, building to the claim that a memecoin will flip the entire stock market.",
      credit: "Post on X · @MustStopMurad"
    },
    {
      x: "https://x.com/_czarcan_/status/2130825557885784559",
      poster: "videos/posters/2026-12-09-quantum-fears-and-a-megaphone.jpg",
      date: "2026-12-10",
      width: 1200,
      height: 720,
      title: "Quantum fears, then a megaphone",
      note: "_czarcan_, 9 December 2026. About a minute. A glitch-styled edit that sets news clips on Bitcoin and quantum-computing fears against dancing Aeons, Warren Buffett and the SPX6900 coin, and ends with Murad shouting “It’s going to 69 trillion” through a megaphone.",
      credit: "Post on X · @_czarcan_"
    },
    {
      x: "https://x.com/MustStopMurad/status/2130395194805657938",
      poster: "videos/posters/2026-12-08-an-spx6900-billboard-truck-by-day.jpg",
      date: "2026-12-09",
      width: 848,
      height: 464,
      title: "An SPX6900 billboard truck, by day",
      note: "Murad, 8 December 2026. About twenty seconds. Street footage of a truck with LED screens parked outside a shopping centre, cycling through an SPX6900 QR code, the “flip the stock market” tagline and images of Warren Buffett, posted with the line “It will be everywhere, and the world will readjust.”",
      credit: "Post on X · @MustStopMurad"
    },
    {
      x: "https://x.com/don_ninguno/status/2129990992640249879",
      poster: "videos/posters/2026-12-07-spread-the-goodness-then-flip-the-stock-market.jpg",
      date: "2026-12-08",
      width: 1908,
      height: 1080,
      title: "Spread the goodness, then flip the stock market",
      note: "don_ninguno, 7 December 2026. About a minute. A speaker on sharing one’s goodness with everyone, cut with nature footage and closing on a call to join in and flip the stock market.",
      credit: "Post on X · @don_ninguno"
    },
    {
      x: "https://x.com/sebstrail/status/2129676122577334582",
      poster: "videos/posters/2026-12-06-a-public-service-announcement-for-the-aeonterminal.jpg",
      date: "2026-12-07",
      width: 675,
      height: 1200,
      title: "A public service announcement for the AeonTerminal",
      note: "sebstrail, 6 December 2026. About three minutes and twenty seconds. A costumed skit, billed as a “Mike Flip The Stocks Exclusive”, recommending the AeonTerminal, a community web portal built by @MikeFlipthe500.",
      credit: "Post on X · @sebstrail"
    },
    {
      x: "https://x.com/1watchoholics/status/2128641602818379938",
      poster: "videos/posters/2026-12-03-an-spx6900-billboard-truck-by-night.jpg",
      date: "2026-12-04",
      width: 1024,
      height: 576,
      title: "An SPX6900 billboard truck, by night",
      note: "1watchoholics, 3 December 2026. About twenty-six seconds. A truck with lit screens on its sides, one showing an SPX6900 QR code and the other anime-style artwork with lines from the community’s “flip the stock market” verse, filmed on a palm-lined street.",
      credit: "Post on X · @1watchoholics"
    },
    {
      x: "https://x.com/gourmandalf/status/2128105680133410952",
      poster: "videos/posters/2026-12-02-warren-buffett-in-spx6900-colours.jpg",
      date: "2026-12-03",
      width: 1280,
      height: 720,
      title: "Warren Buffett, in SPX6900 colours",
      note: "Gourmandalf, 2 December 2026. About forty-nine seconds. An edit of Warren Buffett beside the SPX6900 logo, posted with the caption “RIP” and the community’s motto, “Stop trading and believe in something”, after his death at 96 was reported.",
      credit: "Post on X · @gourmandalf"
    },
    {
      x: "https://x.com/xOllywood35/status/2127771217583128775",
      poster: "videos/posters/2026-12-01-three-minutes-from-sundays-space.jpg",
      date: "2026-12-02",
      width: 720,
      height: 720,
      title: "Three minutes from Sunday’s Space",
      note: "xOllywood35, 1 December 2026. About three minutes and twenty seconds. A cut from Sunday’s SPX6900 Space on X, posted as the poster’s case for holding and buying steadily.",
      credit: "Post on X · @xOllywood35"
    },
    {
      x: "https://x.com/GrillapeTRW/status/2127361894482682124",
      poster: "videos/posters/2026-11-30-spx6900-heads-to-art-basel.jpg",
      date: "2026-12-01",
      width: 675,
      height: 1200,
      title: "SPX6900 heads to Art Basel",
      note: "GrillapeTRW, 30 November 2026. About twenty seconds. A vertical clip counting down five days to an SPX6900 party during Art Basel in Miami on 4 December, cut with community memes.",
      credit: "Post on X · @GrillapeTRW"
    },
    {
      x: "https://x.com/INGE__X__/status/2126986694318530706",
      poster: "videos/posters/2026-11-29-finite-supply-unlimited-believers.jpg",
      date: "2026-11-30",
      width: 1206,
      height: 708,
      title: "A fixed supply, divided among a growing number of believers",
      note: "INGE, 29 November 2026. About twenty-three seconds. Splits 931 million tokens among one, ten and a hundred million hypothetical holders, assuming equal shares.",
      credit: "Post on X · @INGE__X__"
    },
    {
      id: "ap49upiNLQ8",
      date: "2026-11-29",
      title: "Snippets from Sunday’s Volleyball Practice Space",
      note: "Leon, 29 November 2026. About seventeen minutes and thirty-five seconds. A cut of Sunday’s Volleyball Practice Space, with Murad and other regulars, on YouTube as @leon-spx and on X as @leongaban."
    },
    {
      id: "8QfHmsC_CS0",
      date: "2026-11-28",
      title: "The Truth About SPX6900",
      note: "SPX Filmmaker, 2 February 2026. About two minutes and thirty-eight seconds. A short titled “The Truth About SPX6900”."
    },
    {
      id: "n1_dvGj82zA",
      date: "2026-11-27",
      title: "Bitcoin and SPX6900, argued by the Flip The Stock Market crew",
      note: "Flip The Stock Market, 25 November 2026. A livestream of about an hour and six minutes. Four co-hosts set Bitcoin’s fixed supply against SPX6900’s complaint about the wider system, and conclude that plenty of people hold both."
    },
    {
      x: "https://x.com/MustStopMurad/status/2124964992277446975",
      poster: "videos/posters/2026-11-23-only-seen-it-with-bitcoin.jpg",
      date: "2026-11-24",
      width: 1200,
      height: 675,
      title: "Murad has only seen this once before, with Bitcoin",
      note: "MustStopMurad, 23 November 2026. About fifty-three seconds. The clip sets SPX6900 next to Bitcoin, with credit to @STPC_Pro and @Cryptic_Mang.",
      credit: "Post on X · @MustStopMurad"
    },
    {
      id: "tdh4QMHkXMU",
      date: "2026-11-23",
      title: "Murad: The SPX6900 Memecoin Will Flip The US Stock Market",
      note: "NGMI, 22 October 2025. About an hour. Murad on the genesis of the token and why he calls it a movement coin."
    },
    {
      id: "dgEjKVT_KsU",
      date: "2026-11-23",
      title: "Murad explores his memecoin thesis and support for SPX6900",
      note: "The Block, 16 July 2025. Fifty-five minutes with Tim Copeland and Kelvin Sparks. SPX6900 as a meeting point, and the flip as a talking point."
    },
    {
      id: "B6Jzj1wjJTM",
      date: "2026-11-23",
      title: "Persist Forever — Murad on SPX6900 as a belief system",
      note: "Southern Fried Chad, 24 September 2025. About forty-nine minutes. The case that the token is a belief system rather than a trade."
    },
    {
      id: "nFnwrFWfW9w",
      date: "2026-11-23",
      title: "Murad with threadguy, on memecoins in 2026",
      note: "TG Podcast, 20 November 2025. An hour and twelve minutes. Bitcoin, the old list of memes, and the SPX pitch inside a longer interview."
    },
    {
      id: "Urr3BeFqEZY",
      date: "2026-11-23",
      title: "Must Stop Murad — Into the Cognisphere 058",
      note: "Southern Fried Chad, 18 November 2026. A livestream of about an hour and forty-six minutes, with Murad as the guest."
    }
  ],
  events: [
    {
      id: "art-basel-miami-2026",
      type: "in-person",
      title: "SPX6900 Art Basel Miami",
      host: "Marie Rose",
      start: "2026-12-04T23:00:00Z",
      end: "2026-12-05T07:00:00Z",
      timezone: "America/New_York",
      location: "2812 NW 2nd Ave, Miami, FL 33127",
      url: "https://luma.com/x6ngu1f8",
      source: "https://luma.com/x6ngu1f8",
      recurring: "annual",
      inferred: false,
      standing: false,
      article: "art-basel-miami-party",
      note: "A community party during Miami Art Week, 6 p.m. to 2 a.m. Eastern. Free entry, or an $80 ticket. Announced by the official @spx6900 account."
    },
    {
      id: "austin-crypto-curious-2026-12-05",
      type: "in-person",
      title: "Crypto Curious Austin: Bitcoin, Memecoins & What’s Next",
      host: "Ilya",
      start: "2026-12-05T22:00:00Z",
      end: "2026-12-06T01:00:00Z",
      timezone: "America/Chicago",
      location: "Central Market Café (outside table), 4001 N Lamar Blvd, Austin, TX",
      url: "https://www.meetup.com/crypto-curious-austin-bitcoin-memecoins-what-s-next/events/317678409/",
      source: "https://x.com/leongaban/status/2128261097400447099",
      recurring: "weekly-saturday",
      inferred: false,
      standing: false,
      article: "austin-beginners-meetup",
      note: "A beginner-friendly meetup, 4–7 p.m. Central, at an outside table. Announced by @leongaban."
    },
    {
      id: "volleyball-vol-26",
      type: "online",
      title: "SPX6900 Sunday Spaces Volleyball Practice Vol. 26",
      host: "@MustStopMurad",
      start: "2026-12-06T19:00:00Z",
      end: null,
      timezone: "America/New_York",
      location: null,
      url: null,
      source: "https://x.com/MustStopMurad/status/2126824413571985785",
      recurring: "weekly-sunday",
      inferred: true,
      standing: false,
      note: "Usually 2 p.m. Eastern, 7 p.m. UTC. The live link is typically posted on Saturday."
    },
    {
      id: "mondaeon-2026-12-07",
      type: "online",
      title: "Mondaeon",
      host: "@MikeFlipthe500",
      start: "2026-12-07T21:15:00Z",
      end: null,
      timezone: "America/New_York",
      location: null,
      url: null,
      source: "https://x.com/MikeFlipthe500/status/2127455577076879717",
      recurring: "weekly-monday",
      inferred: true,
      standing: false,
      note: "Usually 4:15 p.m. Eastern, 9:15 p.m. UTC, with @sebstrail. The link is typically posted the same day."
    },
    {
      id: "austin-crypto-curious-2026-12-12",
      type: "in-person",
      title: "Crypto Curious Austin: Bitcoin, Memecoins & What’s Next",
      host: "Ilya",
      start: "2026-12-12T22:00:00Z",
      end: "2026-12-13T01:00:00Z",
      timezone: "America/Chicago",
      location: "Central Market, 4001 N Lamar Blvd, Austin, TX",
      url: "https://www.meetup.com/crypto-curious-austin-bitcoin-memecoins-what-s-next/events/317752778/",
      source: "https://x.com/ilyaeon_alt/status/2130399847446630734",
      recurring: "weekly-saturday",
      inferred: false,
      standing: false,
      note: "A beginner-friendly meetup, 4–7 p.m. Central, at Central Market. Shared by @ilyaeon_alt."
    },
    {
      id: "volleyball-vol-27",
      type: "online",
      title: "SPX6900 Sunday Spaces Volleyball Practice Vol. 27",
      host: "@MustStopMurad",
      start: "2026-12-13T19:00:00Z",
      end: null,
      timezone: "America/New_York",
      location: null,
      url: null,
      source: "https://x.com/MustStopMurad/status/2131911617524715917",
      recurring: "weekly-sunday",
      inferred: false,
      standing: false,
      note: "Usually 2 p.m. Eastern, 7 p.m. UTC. The live link is typically posted on Saturday."
    },
    {
      id: "mondaeon-2026-12-14",
      type: "online",
      title: "Mondaeon",
      host: "@MikeFlipthe500",
      start: "2026-12-14T21:15:00Z",
      end: null,
      timezone: "America/New_York",
      location: null,
      url: null,
      source: "https://x.com/MikeFlipthe500/status/2127455577076879717",
      recurring: "weekly-monday",
      inferred: true,
      standing: false,
      note: "Usually 4:15 p.m. Eastern, 9:15 p.m. UTC, with @sebstrail. The link is typically posted the same day."
    },
    {
      id: "volleyball-vol-28",
      type: "online",
      title: "SPX6900 Sunday Spaces Volleyball Practice Vol. 28",
      host: "@MustStopMurad",
      start: "2026-12-20T19:00:00Z",
      end: null,
      timezone: "America/New_York",
      location: null,
      url: null,
      source: "https://x.com/MustStopMurad/status/2131911617524715917",
      recurring: "weekly-sunday",
      inferred: true,
      standing: false,
      note: "Usually 2 p.m. Eastern, 7 p.m. UTC. The live link is typically posted on Saturday."
    },
    {
      id: "mondaeon-2026-12-21",
      type: "online",
      title: "Mondaeon",
      host: "@MikeFlipthe500",
      start: "2026-12-21T21:15:00Z",
      end: null,
      timezone: "America/New_York",
      location: null,
      url: null,
      source: "https://x.com/MikeFlipthe500/status/2127455577076879717",
      recurring: "weekly-monday",
      inferred: true,
      standing: false,
      note: "Usually 4:15 p.m. Eastern, 9:15 p.m. UTC, with @sebstrail. The link is typically posted the same day."
    },
    {
      id: "amsterdam-crypto-curious-2026-12-18",
      type: "in-person",
      title: "Crypto Curious Amsterdam: last meetup of the year",
      host: "InnerCapital89",
      start: "2026-12-18T18:30:00Z",
      end: null,
      timezone: "Europe/Amsterdam",
      location: "Hannekes Boom, Amsterdam",
      url: "https://www.meetup.com/amsterdam-crypto-curious/events/317383380/",
      source: "https://x.com/InnerCapital89/status/2131360975840268374",
      recurring: null,
      inferred: false,
      standing: false,
      note: "The regular Crypto Curious Amsterdam meetup, 7:30 p.m. local time. Drinks and casual crypto talk; beginners welcome. Announced by @InnerCapital89."
    },
    {
      id: "sunday-spaces",
      type: "online",
      title: "SPX6900 Sunday Spaces Volleyball Practice",
      host: "@MustStopMurad",
      start: null,
      end: null,
      timezone: "America/New_York",
      location: null,
      url: null,
      source: "https://x.com/MustStopMurad/status/2065173015537631578",
      recurring: "weekly-sunday",
      inferred: false,
      standing: true,
      note: "Every Sunday, usually 2 p.m. Eastern, 7 p.m. UTC, on Murad’s account. The reminder and Space link are typically posted on Saturday."
    },
    {
      id: "mondaeon",
      type: "online",
      title: "Mondaeon",
      host: "@MikeFlipthe500",
      start: null,
      end: null,
      timezone: "America/New_York",
      location: null,
      url: null,
      source: "https://x.com/MikeFlipthe500/status/2124934336914883017",
      recurring: "weekly-monday",
      inferred: false,
      standing: true,
      note: "Every Monday, usually 4:15 p.m. Eastern, 9:15 p.m. UTC, hosted with @sebstrail."
    },
    {
      id: "austin-crypto-curious",
      type: "in-person",
      title: "Crypto Curious Austin",
      host: "Ilya",
      start: null,
      end: null,
      timezone: "America/Chicago",
      location: "Central Market, 4001 N Lamar Blvd, Austin, TX",
      url: "https://www.meetup.com/crypto-curious-austin-bitcoin-memecoins-what-s-next/",
      source: "https://www.meetup.com/crypto-curious-austin-bitcoin-memecoins-what-s-next/",
      recurring: "weekly-saturday",
      inferred: false,
      standing: true,
      note: "Organisers describe this as weekly on Saturdays, 4–7 p.m. local time, at Central Market. A dated meeting for Saturday, 12 December 2026 is listed under Upcoming."
    },
    {
      id: "nyc-central-park-2026-11-07",
      type: "in-person",
      title: "SPX6900 Central Park meetup",
      host: "@Cryptic_Mang",
      start: "2026-11-07T17:00:00Z",
      end: "2026-11-07T23:00:00Z",
      timezone: "America/New_York",
      location: "Grand Army Plaza, southeast corner of Central Park, New York",
      url: null,
      source: "https://x.com/MustStopMurad/status/2118060917544133035",
      recurring: null,
      inferred: false,
      standing: false,
      note: "Announced by @MustStopMurad as the first major New York meetup."
    },
    {
      id: "carolinaeon-2026-06-27",
      type: "in-person",
      title: "CarolinAeon Conference",
      host: "Community",
      start: "2026-06-27T16:00:00Z",
      end: "2026-06-27T22:00:00Z",
      timezone: "America/New_York",
      location: "Greenville, South Carolina",
      url: "https://www.youtube.com/watch?v=KKo8VcBH82Y",
      source: "https://x.com/spx6900/status/2070867731029651951",
      recurring: null,
      inferred: false,
      standing: false,
      note: "A free community conference, 12–6 p.m. Eastern, with a public livestream."
    },
    {
      id: "amsterdam-2026-05-09",
      type: "in-person",
      title: "SPX6900 Amsterdam Conference",
      host: "Community",
      start: "2026-05-09T07:30:00Z",
      end: "2026-05-09T16:00:00Z",
      timezone: "Europe/Amsterdam",
      location: "Meet Berlage, 9 Oudebrugsteeg, 1012 JN Amsterdam",
      url: "https://my.weezevent.com/spx6900-conference-amsterdam",
      source: "https://my.weezevent.com/spx6900-conference-amsterdam",
      recurring: null,
      inferred: false,
      standing: false,
      note: "The first European conference, 9:30 a.m. to 6 p.m. local time, at the former Amsterdam Stock Exchange."
    },
    {
      "id": "barcelona-2027-05-08",
      "type": "in-person",
      "title": "SPX6900 European Conference, Barcelona",
      "host": "Community",
      "start": "2027-05-08T10:00:00Z",
      "end": null,
      "timezone": "Europe/Madrid",
      "location": "Barcelona, Spain (venue to be announced)",
      "url": null,
      "source": "https://x.com/aeon1414/status/2126318661891682628",
      "recurring": null,
      "inferred": false,
      "standing": false,
      "article": "barcelona-in-may",
      "when_label": "Saturday, 8 May 2027 · Times to be announced",
      "note": "The second European conference, announced by @aeon1414. Venue, times and tickets not yet announced."
    }
  ]
};
