MUT=[
('no depth reset','        del last_letters[depth + 1:]\n',''),
('any roman after a letter',"and marker == chr(ord(last_letters[depth]) + 1):",":"),
('+1 -> +2',"chr(ord(last_letters[depth]) + 1)","chr(ord(last_letters[depth]) + 2)"),
('lower not mapped',"{'uroman': 'ualpha', 'lroman': 'lalpha'}","{'uroman': 'ualpha'}"),
('upper not mapped',"{'uroman': 'ualpha', 'lroman': 'lalpha'}","{'lroman': 'lalpha'}"),
('letter memory not updated after I',"        if family in ('ualpha', 'lalpha'):\n            last_letters[depth] = marker","        if family in ('ualpha', 'lalpha') and marker not in 'IVXivx':\n            last_letters[depth] = marker"),
('reset own depth too','del last_letters[depth + 1:]','del last_letters[depth:]'),
]
