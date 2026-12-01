import os
import random
import sys
import time

import pygame as pg


WIDTH, HEIGHT = 1100, 650
DELTA = {
    pg.K_UP: (0, -5),
    pg.K_DOWN: (0, +5),
    pg.K_LEFT: (-5, 0),
    pg.K_RIGHT: (+5, 0),
}
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(rct: pg.Rect) -> tuple[bool, bool]:
    """
    引数：こうかとんRect or 爆弾Rect (Surfaceじゃないよ)
    戻り値：タプル(横方向判定結果, 縦方向判定結果)
    画面内ならTrue, 画面外ならFalse
    """
    yoko, tate = True, True
    if rct.left < 0 or WIDTH < rct.right:  # 横方向のはみ出し判定
        yoko = False
    if rct.top < 0 or HEIGHT < rct.bottom:  # 縦方向のはみ出し判定
        tate = False
    return yoko, tate


def gameover(screen: pg.Surface) -> None:
    """
    ゲームオーバー画面を5秒間表示する
    引数：画面Surface
    戻り値：なし
    """ 
    black_img = pg.Surface((WIDTH, HEIGHT))  # 1.空のSurfaceを作る
    pg.draw.rect(black_img, (0, 0, 0), (0, 0, WIDTH, HEIGHT))  # 黒い矩形の描画
    black_img.set_alpha(200)  # 2.半透明にする
    font = pg.font.Font(None, 80)  # 3.文字を書く
    txt_img = font.render("Game Over", True, (255, 255, 255))
    txt_rct = txt_img.get_rect(center=(WIDTH // 2, HEIGHT // 2))
    black_img.blit(txt_img, txt_rct)
    cry_img = pg.image.load("fig/8.png")  # 4.泣いているこうかとん
    black_img.blit(cry_img, cry_img.get_rect(midright=(txt_rct.left - 20, HEIGHT // 2)))
    black_img.blit(cry_img, cry_img.get_rect(midleft=(txt_rct.right + 20, HEIGHT // 2)))
    screen.blit(black_img, (0, 0))  # 5.画面に貼る
    pg.display.update()  # 6.表示して5秒待つ
    time.sleep(5)


def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:
    """
    大きさの異なる爆弾Surfaceのリストと加速度のリストを作る
    引数：なし
    戻り値：タプル（爆弾Surfaceのリスト，加速度のリスト）
    """
    bb_imgs = []
    for r in range(1, 11):
        bb_img = pg.Surface((20*r, 20*r))  # 段階rに応じた大きさ
        pg.draw.circle(bb_img, (255, 0, 0), (10*r, 10*r), 10*r)  # 赤い円
        bb_img.set_colorkey((0, 0, 0))  # 黒部分を透明にする
        bb_imgs.append(bb_img)
    bb_accs = [a for a in range(1, 11)]  # 加速度のリスト
    return bb_imgs, bb_accs


def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:
    """
    移動量タプルと，その方向を向いたこうかとん画像の辞書を作る
    引数：なし
    戻り値：辞書（キー：移動量タプル，値：こうかとんSurface）
    """
    kk_img0 = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)  # 左向き
    kk_img = pg.transform.flip(kk_img0, True, False)  # 左右反転して右向き
    return {
        (0, 0): kk_img0,  # キー押下がない場合
        (+5, 0): kk_img,  # 右
        (+5, -5): pg.transform.rotozoom(kk_img, 45, 1.0),  # 右上
        (0, -5): pg.transform.rotozoom(kk_img, 90, 1.0),  # 上
        (-5, -5): pg.transform.rotozoom(kk_img0, -45, 1.0),  # 左上
        (-5, 0): kk_img0,  # 左
        (-5, +5): pg.transform.rotozoom(kk_img0, 45, 1.0),  # 左下
        (0, +5): pg.transform.rotozoom(kk_img, -90, 1.0),  # 下
        (+5, +5): pg.transform.rotozoom(kk_img, -45, 1.0),  # 右下
    }


def calc_orientation(org: pg.Rect, dst: pg.Rect,
                     current_xy: tuple[float, float]) -> tuple[float, float]:
    """
    orgからdstへ向かう方向ベクトルを計算する
    引数1 org：爆弾Rect
    引数2 dst：こうかとんRect
    引数3 current_xy：計算前の方向ベクトル
    戻り値：ノルムが√50の方向ベクトル（距離300未満なら計算前の方向ベクトル）
    """
    x_diff = dst.centerx - org.centerx  # 横方向の差
    y_diff = dst.centery - org.centery  # 縦方向の差
    norm = (x_diff**2 + y_diff**2) ** 0.5  # 爆弾とこうかとんの距離
    if norm < 300:  # 近すぎるときは慣性で今の方向に進む
        return current_xy
    return x_diff / norm * 50**0.5, y_diff / norm * 50**0.5  # 長さを√50にそろえる


def main():
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")    
    kk_imgs = get_kk_imgs()  # 移動方向と画像の辞書
    kk_img = kk_imgs[(0, 0)]  # 最初は止まっている向き
    kk_rct = kk_img.get_rect()
    kk_rct.center = 300, 200
    bb_img = pg.Surface((20, 20))  # 空のSurfaceの作成
    pg.draw.circle(bb_img, (255, 0, 0), (10, 10), 10)  # 赤い円の描画
    bb_img.set_colorkey((0, 0, 0))  # 黒部分の透過
    bb_rct = bb_img.get_rect()  # 爆弾Rectの取得
    bb_rct.centerx = random.randint(0, WIDTH)  # 爆弾の初期横座標
    bb_rct.centery = random.randint(0, HEIGHT)  # 爆弾の初期縦座標
    vx, vy = +5, +5  # 爆弾の速度
    bb_imgs, bb_accs = init_bb_imgs()  # 爆弾の画像リストと加速度リスト
    clock = pg.time.Clock()
    tmr = 0
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT: 
                return

        if kk_rct.colliderect(bb_rct):  # こうかとんと爆弾がぶつかったら
            print("ゲームオーバー")
            gameover(screen)  # ゲームオーバー画面を表示
            return   # ゲームオーバー
        screen.blit(bg_img, [0, 0]) 

        key_lst = pg.key.get_pressed()
        sum_mv = [0, 0]
        # if key_lst[pg.K_UP]:
        #     sum_mv[1] -= 5
        # if key_lst[pg.K_DOWN]:
        #     sum_mv[1] += 5
        # if key_lst[pg.K_LEFT]:
        #     sum_mv[0] -= 5
        # if key_lst[pg.K_RIGHT]:
        #     sum_mv[0] += 5
        for key, mv in DELTA.items():
            if key_lst[key]:
                sum_mv[0] += mv[0]  # 横移動量
                sum_mv[1] += mv[1]  # 縦移動量
        kk_rct.move_ip(sum_mv)
        if check_bound(kk_rct) != (True, True):  # 横か縦のどちらかがはみ出していたら
            kk_rct.move_ip(-sum_mv[0], -sum_mv[1])  # 更新前の位置に戻す
        kk_img = kk_imgs[tuple(sum_mv)]  # 移動方向に応じた画像を選ぶ
        screen.blit(kk_img, kk_rct)

        idx = min(tmr // 500, 9)  # 10秒ごとに段階を上げる（最大9）
        vx, vy = calc_orientation(bb_rct, kk_rct, (vx, vy))  # こうかとんの方向へ
        avx = vx * bb_accs[idx]  # 加速後の横速度
        avy = vy * bb_accs[idx]  # 加速後の縦速度
        bb_img = bb_imgs[idx]  # 段階に応じた大きさの爆弾
        bb_rct.width = bb_img.get_rect().width  # Rectの大きさを合わせる
        bb_rct.height = bb_img.get_rect().height
        bb_rct.move_ip(avx, avy)  # 爆弾の移動
        yoko, tate = check_bound(bb_rct)
        if not yoko:  # 横方向にはみ出ていたら
            vx *= -1  # vxの符号を反転させる
        if not tate:  # 縦方向にはみ出ていたら
            vy *= -1  # vyの符号を反転させる
        screen.blit(bb_img, bb_rct)  # 爆弾の描画
        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
