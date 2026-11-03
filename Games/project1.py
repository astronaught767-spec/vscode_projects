print("last stick")

ins=input("do you want to get instructions (yes/no): ")
if ins.lower() == "yes":
    print("Here are the instructions for the game.")
    print("You and your opponent take turns picking up sticks.")
    print("You can pick up 1, 2, or 3 sticks on your turn.")
    print("The player who picks up the last stick wins.")
    print("Good luck!")
else:
    print("Let's start the game!")

sticks=21
print("There are", sticks, "sticks to start with.")

player1 = input("Enter the name of player 1: ")
player2 = input("Enter the name of player 2: ")

print(player1, "will go first.")
print(player2, "will go second.")

current_player = player1

while sticks > 0:
    print("\nThere are", sticks, "sticks remaining.")

    choice= int(input(f"{current_player}, how many sticks do you want to pick up (1-3)? "))
    if choice < 1 or choice > 3 or choice > sticks:
        print("Please pick a valid number of sticks.")
        continue
    stick=sticks-choice
    sticks=stick
    print("There are", sticks, "sticks remaining.")

    if sticks == 0:
        print(current_player, "picked up the last stick and loses!")
        break

    current_player = player2 if current_player == player1 else player1

print("Game over.")