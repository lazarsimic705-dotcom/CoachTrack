from ui.app import App
#from login import ask_login

#user = ask_login()
#if user is None:
    #raise SystemExit
#user_id, user_name = user

user_id, user_name = 1, "Test"

if __name__ == "__main__":
    App(user_id, user_name).run()