"""Story class for "Why diversify?". t = Maya (teacher), j = Raj (student).

Line: (id, who, scene, text to show, text to speak if different)   Question: (ask, [right, wrong...], why)
Audio clips are audio/<id>.mp3, made with the Kokoro voice model (Apache 2.0), voices hf_alpha and hm_psi.
"""
STORY = [
 ("s01", "t", "class", "Hello hello! Welcome to class! I'm Maya, and this is my friend Raj.", "Hello, hello! Welcome to class! I'm Maya, and this is my friend, Raj!"),
 ("s02", "j", "class", "Miss! Miss! I have a brilliant plan. I am going to be RICH!", "Miss! Miss! I have a brilliant plan! I am going to be rich!"),
 ("s03", "t", "class", "Oh, really? Come on, tell us!"),
 ("s04", "j", "umbrella", "I'll put ALL my money, ₹10,000, into one umbrella shop. Everybody needs umbrellas!", "I'll put all my money, ten thousand rupees, into one umbrella shop! Everybody needs umbrellas!"),
 ("What could go wrong with Raj's plan?", ["It may not rain this year", "Umbrellas are too colourful", "Nothing, it is perfect"], "One shop, one season, one risk."),
 ("s05", "t", "rain", "Let's find out! Year one... and here comes the rain!"),
 ("s06", "j", "rain", "Yes! Look at that! 30% profit! I told you!", "Yes! Look at that! Thirty percent profit! I told you!"),
 ("s07", "t", "sun", "Wait for it... Year two. Not one drop of rain!"),
 ("s08", "j", "sun", "Oh no! Nobody is buying! I lost 10%!", "Oh no! Nobody is buying! I lost ten percent!"),
 ("s09", "t", "ice", "Now look across the road. Who is smiling today?"),
 ("s10", "j", "ice", "The ice cream shop! On hot days, everybody wants ice cream!"),
 ("s11", "t", "ice", "Exactly! When umbrellas sleep, ice cream wakes up! So, what should Raj do?", "Exactly! When umbrellas sleep, ice cream wakes up! So, what should Raj do?"),
 ("What should Raj do with his ₹10,000?", ["Put half in each shop", "Move everything to ice cream", "Keep everything in umbrellas"], "When one shop has a bad year, the other has a good one."),
 ("s12", "t", "both", "Let's test it! ₹5,000 in umbrellas, and ₹5,000 in ice cream.", "Let's test it! Five thousand in umbrellas, and five thousand in ice cream!"),
 ("s13", "j", "both", "Rainy year: umbrellas +30%, ice cream -10%. Dry year: just the opposite!", "Rainy year! Umbrellas, plus thirty. Ice cream, minus ten. Dry year? Just the opposite!"),
 ("s14", "t", "both", "Now, the big question! What does Raj earn in a rainy year?", "Now, the big question! What does Raj earn in a rainy year?"),
 ("Half in umbrellas (+30%), half in ice cream (-10%). Total return?", ["10%", "20%", "30%"], "Half of 30 is 15. Half of -10 is -5. 15 - 5 = 10%."),
 ("s15", "j", "calm", "10% when it rains, 10% when it's dry! Miss, I can finally sleep at night!", "Ten percent when it rains! Ten percent when it's dry! Miss, I can finally sleep at night!"),
 ("s16", "t", "calm", "And that, my friends, is DIVERSIFICATION! Don't put all your money where one bad year can hurt it.", "And that, my friends, is diversification! Don't put all your money where one bad year can hurt it."),
 ("s17", "j", "umbrella", "So if I buy TEN umbrella shops, I am super safe!", "So, if I buy ten umbrella shops, I am super safe!"),
 ("s18", "t", "umbrella", "Oh, no no! Nice try, Raj!", "Oh, no no! Nice try, Raj!"),
 ("Are ten umbrella shops a diversified portfolio?", ["No, they all suffer together", "Yes, ten is a big number"], "More of the same thing is still the same risk."),
 ("s19", "t", "both", "The secret is not MORE things. It is DIFFERENT things that don't fall together. In the exam, call it low correlation.", "The secret is not more things. The secret is different things, that don't fall together! In your exam, call it, low correlation."),
 ("s20", "t", "calm", "One honest warning! Real shares rarely move exactly opposite. So diversification reduces risk. It does not remove it."),
 ("s21", "j", "calm", "Reduce, not remove. Got it, Miss!"),
 ("s22", "t", "class", "Superb! Now go and take the quick test. See you in the next class!"),
]
REACT = [
 ("r1", "t", "Yes! Brilliant!"), ("r2", "j", "Wow! You are faster than me!"), ("r3", "t", "Superb! That's exactly right!"), ("r4", "j", "Correct! High five!"),
 ("w1", "t", "Ooh, close! Think once more."), ("w2", "j", "Don't worry! I also said that!"),
]


def as_data():
    steps = [{"ask": x[0], "options": x[1], "why": x[2]} if isinstance(x[1], list) else {"id": x[0], "who": x[1], "scene": x[2], "text": x[3]} for x in STORY]
    return {"steps": steps, "react": [{"id": i, "who": w, "text": t} for i, w, t in REACT]}


def spoken():
    return [(x[0], x[1], x[-1]) for x in STORY if not isinstance(x[1], list)] + REACT
