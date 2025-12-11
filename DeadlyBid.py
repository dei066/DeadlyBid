import random
import time

class Player:
    def __init__(self, name, is_ai=False):
        self.name = name
        self.life = 10
        self.hand = []
        self.is_ai = is_ai

    def is_alive(self):
        return self.life > 0

class Game:
    def __init__(self):
        self.p1 = Player("あなた", is_ai=False)
        self.cpu = Player("CPU", is_ai=True)
        self.full_deck = list(range(1, 11))
        self.auction_cards = []
        self.unknown_cards = [] 

    def start_game(self):
        print("=== ゲーム開始 ===")
        print("【AI戦略】不動の巨人型：即死攻撃以外で、先制（小さい数字）には1ライフも払いません。")
        
        random.shuffle(self.full_deck)
        self.auction_cards = self.full_deck[:5]
        self.unknown_cards = list(range(1, 11))

        self.auction_phase()
        
        if not self.p1.is_alive() or not self.cpu.is_alive():
            self.check_winner(early_stop=True)
            return

        self.battle_phase()

    def auction_phase(self):
        print("\n--- 競りフェイズ ---")
        print("※重要：入札したライフは、競りに負けても消費されます！（オール・ペイ方式）")
        
        for i, card in enumerate(self.auction_cards):
            if not self.p1.is_alive() or not self.cpu.is_alive():
                break

            print(f"\n【競り {i+1}/5】 対象カード: [ {card} ]")
            print(f"あなた HP: {self.p1.life} (手札:{self.p1.hand}) | CPU HP: {self.cpu.life}")
            
            p1_bid = self.get_player_bid()
            
            # ★引数に self.p1.hand を追加
            cpu_bid = self.get_cpu_bid(card, self.p1.life, self.p1.hand)
            
            print(f"→ あなた: {p1_bid} | CPU: {cpu_bid}")
            time.sleep(1)

            # 支払い処理
            self.p1.life -= p1_bid
            self.cpu.life -= cpu_bid
            print(f"  [支払い] あなた: -{p1_bid} (残{self.p1.life}) | CPU: -{cpu_bid} (残{self.cpu.life})")

            # 死亡判定
            if not self.p1.is_alive() or not self.cpu.is_alive():
                print(">> 競りの支払いでライフが尽きました！")
            
            # カード分配
            if p1_bid == 0 and cpu_bid == 0:
                print(">> 流局 (Pass)")
            elif p1_bid > cpu_bid:
                print(f"あなたが [ {card} ] を獲得")
                self.p1.hand.append(card)
            elif cpu_bid > p1_bid:
                print(f"CPUが [ {card} ] を獲得")
                self.cpu.hand.append(card)
            else:
                print(f">> 同額({p1_bid})のため消滅！")

    def get_cpu_bid(self, current_card, player_hp, player_hand):
        """
        AIロジック v14：「スマート・ベット（Smart Bet）」
        起死回生の場面でも、全財産を投げ打つのではなく、
        「相手が出しそうな額 + 1」を狙って、次のターンの入札資金(ライフ)を残す。
        """
        ai_life = self.cpu.life
        ai_max_bid = ai_life - 1
        if ai_max_bid <= 0: return 0

        player_max_bid = player_hp - 1
        if player_max_bid < 0: player_max_bid = 0

        # 手札情報
        enemy_is_faster = False
        if player_hand:
            if min(player_hand) < current_card:
                enemy_is_faster = True
        
        # 状況フラグ
        is_lethal = (current_card >= player_hp)
        
        # -------------------------------------------------
        # 1. 現状分析（絶望チェッカー）
        # -------------------------------------------------
        current_outlook = "UNKNOWN"
        if len(self.cpu.hand) > 0 and len(player_hand) > 0:
            my_max_dmg = max(self.cpu.hand)
            enemy_max_dmg = max(player_hand)
            # 自分の最大火力で倒せず、かつ相手の最大火力で死ぬなら絶望
            if my_max_dmg < player_hp and enemy_max_dmg >= ai_life:
                 current_outlook = "LOSE"
        elif len(self.cpu.hand) == 0 and len(player_hand) > 0:
             current_outlook = "LOSE"

        # 2. 起死回生チェック
        is_game_changer = False
        if current_outlook == "LOSE":
            # このカードなら勝てる見込みがあるか？
            # (例: [7]を取れば、相手[10]より速くて倒せる)
            if current_card >= player_hp:
                is_game_changer = True

        # -------------------------------------------------
        # 3. 入札額の決定
        # -------------------------------------------------

        # 【A】勝利確定 (Checkmate)
        # これを取れば「戦闘フェイズで100%勝てる」なら、後のことは考えなくていい。全ツッパ。
        # ※ is_game_changer との違い: 
        #    Checkmate = 取れば即ゲーム終了勝利
        #    Game Changer = 取れば負け確が消えるが、まだ次があるかもしれない
        can_outbid = (ai_max_bid > player_max_bid)
        will_be_faster = (not enemy_is_faster)
        
        if can_outbid and will_be_faster and is_lethal:
            return player_max_bid + 1

        # 【B】起死回生 (Game Changer)
        # 負け確を回避するために絶対欲しい。でも次のターンがあるなら節約したい。
        if is_game_changer:
            # 相手はいくら出してくるか？（相手の評価額を推測）
            
            # 推測1: 相手にとっての適正価格 (HP - Card)
            p_fair_val = player_hp - current_card
            if p_fair_val < 0: p_fair_val = 0
            
            # 推測2: 相手のブロック意識
            # 自分が死ぬわけじゃないなら、相手も全財産は出さないはず。
            # 「適正価格 + α」くらいが関の山。
            predicted_p_bid = p_fair_val + 2
            
            # ただし、相手の最大所持金は超えない
            predicted_p_bid = min(predicted_p_bid, player_max_bid)
            
            # ★スマート入札: 相手の予測額 + 1
            smart_bid = predicted_p_bid + 1
            
            # 自分の財布と相談
            # 全力出しても足りないなら、全力出すしかない
            if smart_bid > ai_max_bid:
                return ai_max_bid
            else:
                return smart_bid

        # 【C】通常ロジック (v12ベース)
        # -------------------------------------------------
        base_bid = 0
        is_danger_for_me = (current_card >= ai_life)

        if current_card >= 6:
            fair_bid = ai_life - current_card
            if fair_bid <= 0: fair_bid = 0
            base_bid = fair_bid
        else:
            base_bid = min(current_card - 1, 3)
            if base_bid < 0: base_bid = 0

        # ゆらぎ
        rng = random.random()
        if rng < 0.20 and not is_danger_for_me:
            base_bid = 0
        elif rng < 0.40 and current_card >= 7:
            base_bid += random.randint(1, 3)
        else:
            base_bid += random.randint(-1, 1)
        
        # 範囲修正
        if base_bid < 0: base_bid = 0
        if base_bid > ai_max_bid: base_bid = ai_max_bid

        # -------------------------------------------------
        # 4. 自殺・破産防止シミュレーション
        # -------------------------------------------------
        final_bid = 0
        for bid in range(base_bid, -1, -1):
            future_hp = ai_life - bid
            is_suicide = False
            
            # ★ユーザー指摘への対応:
            # これを取っても即勝利(Lethal)じゃないなら、
            # 「残りライフ1（＝次のターン入札不可）」になるのは避ける。
            # 最低でも2は残したい。
            if not is_lethal:
                if future_hp < 2: 
                    # 残り1以下になるなら却下して下げる
                    # (ただし、競りがもう無いなら突っ込んでもいいが、安全策で)
                    continue

            # 相手の手札による確定死チェック
            for p_card in player_hand:
                if p_card < current_card:
                    if p_card >= future_hp:
                        is_suicide = True
                        break
                elif current_card < p_card:
                     if current_card < player_hp: 
                         if p_card >= future_hp:
                             is_suicide = True
                             break
            
            if is_suicide:
                continue
            else:
                final_bid = bid
                break
        
        return final_bid
    
    def get_player_bid(self):
        while True:
            try:
                max_bid = self.p1.life - 1
                if max_bid < 0: max_bid = 0
                val = int(input(f"入札 (0〜{max_bid}): "))
                if 0 <= val <= max_bid: return val
            except ValueError: pass

    

    def battle_phase(self):
        print("\n--- 戦闘フェイズ ---")
        print(f"CPU手札枚数: {len(self.cpu.hand)}")
        random.shuffle(self.p1.hand)
        random.shuffle(self.cpu.hand)
        
        while (self.p1.hand or self.cpu.hand) and self.p1.is_alive() and self.cpu.is_alive():
            card_p1 = self.p1.hand.pop(0) if self.p1.hand else None
            card_cpu = self.cpu.hand.pop(0) if self.cpu.hand else None
            
            p1_str = f"[ {card_p1} ]" if card_p1 else "[ - ]"
            cpu_str = f"[ {card_cpu} ]" if card_cpu else "[ - ]"
            print(f"\nあなた{p1_str} vs CPU{cpu_str}")
            
            dmg_p1 = 0
            dmg_cpu = 0
            
            if card_p1 and not card_cpu:
                dmg_cpu = card_p1
            elif not card_p1 and card_cpu:
                dmg_p1 = card_cpu
            elif card_p1 and card_cpu:
                # どっちが先制でも、生き残れば殴り返す処理
                if card_p1 < card_cpu: # あなたが先
                    dmg_cpu = card_p1
                    if self.cpu.life - dmg_cpu > 0: # CPU生存→反撃
                        dmg_p1 = card_cpu
                    else: # CPU死亡
                        pass 
                elif card_cpu < card_p1: # CPUが先
                    dmg_p1 = card_cpu
                    if self.p1.life - dmg_p1 > 0: # あなた生存→反撃
                        dmg_cpu = card_p1
                    else:
                        pass
                else: # 同時
                    dmg_p1 = card_cpu
                    dmg_cpu = card_p1

            if dmg_p1 > 0:
                print(f"あなたは {dmg_p1} ダメージを受けた！")
                self.p1.life -= dmg_p1
            if dmg_cpu > 0:
                print(f"CPUは {dmg_cpu} ダメージを受けた！")
                self.cpu.life -= dmg_cpu
                
            print(f"残HP -> あなた: {self.p1.life} | CPU: {self.cpu.life}")
            time.sleep(1)

    def check_winner(self, early_stop=False):
        print("\n=== 決着 ===")
        if self.p1.life > 0 and self.cpu.life <= 0:
            print("YOU WIN!")
        elif self.cpu.life > 0 and self.p1.life <= 0:
            print("YOU LOSE...")
        else:
            if self.p1.life > self.cpu.life: print("判定勝ち (Life差)")
            elif self.cpu.life > self.p1.life: print("判定負け (Life差)")
            else: print("DRAW")

if __name__ == "__main__":
    game = Game()
    game.start_game()