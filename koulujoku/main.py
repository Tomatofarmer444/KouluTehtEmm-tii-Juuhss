#Note to self:
#What the fuck am i doing with my life honestly
#This shit so ass bro i hate everything about this
#But oh well, fuck it. I dont care
#Fuck the weak for using hints. Ill count them anyways>:)
#IM EVIL MOTHERFUCKER. I DONT CARE IF YOU SPAM THE HINT BUTTON. ILL COUNT IT ANYWAYS
#    #Fsociety 2026>:)
import crypting
import os
import tkinter as tk
from parser import parse_tasks
import taskc
import time

assert os.path.exists("fs.txt"), "File fs.txt does not exist. Please create it before running the script."
decompressed_tasks = []

currentHintIndex = 0
hintsUsed=0
errors=0
currentTaskIndex = -1#neat litle fucker to keep the fucking ass index in 0 when fucking starting the program
#for fucksake i cant take this shit anymore ive been doing this for 4 fucking hours
#fuck me and fuck everybody else.
starttime = None
activeframe = None#potentially unused. idk bro just leave it in.
def toggle():
    try:
        # Check to see if the root window has a child named "szoveg", and if so destroy it
        root.nametowidget('.virhe').destroy()
    except:
        # Otherwise, create a label named "szoveg"
        v = tk.Label(root, text="Virheellinen vastaus!", name="virhe")
        v.pack()
def showhint():
    global currentHintIndex, hintsUsed
    stophint()  # Remove any existing hint before showing a new one
    v = tk.Label(root, text="Vihje: "+decompressed_tasks[currentTaskIndex]["hints"][currentHintIndex], name="vihje")
    v.pack()
    if currentHintIndex < len(decompressed_tasks[currentTaskIndex]["hints"]) - 1:
        currentHintIndex += 1
    else:
        currentHintIndex = 0
    hintsUsed += 1#cruel world; count hints used anyways when user spas the button. no mercy for the weak>:)

def stophint():
    try:
        root.nametowidget('.vihje').destroy()
    except:
        pass
def next_task():
    global currentTaskIndex
    stophint()  # Remove any existing hint when moving to the next task
    ucheck_vars.clear()  # Clear the list of checkbox variables for the next task
    for w in cftcbframe.winfo_children():
        w.destroy()
    if currentTaskIndex < len(decompressed_tasks) - 1:
        
        currentTaskIndex += 1
        if decompressed_tasks[currentTaskIndex]["type"] == 0:
            task_frame_c.pack_forget()
            task_frame_t.pack(expand=True)
            tftl.configure(text=f"Tehtävä{currentTaskIndex+1}: {decompressed_tasks[currentTaskIndex]['id']}")
            tftk.configure(text=decompressed_tasks[currentTaskIndex]["desc"])
            try:
                root.nametowidget('.virhe').destroy()  
            except:
                pass
            tftb.delete("1.0", tk.END)
            base = decompressed_tasks[currentTaskIndex]["base"]
            tftb.insert(tk.END, "#vastaus ei ole case sensitive, ...\n" + (base if base and base != "None" else ""))
        elif decompressed_tasks[currentTaskIndex]["type"] == 1:
            task_frame_t.pack_forget()
            task_frame_c.pack(expand=True)
            cftl.configure(text=f"Tehtävä{currentTaskIndex+1}: {decompressed_tasks[currentTaskIndex]['id']}")
            cftk.configure(text=decompressed_tasks[currentTaskIndex]["desc"])
            try:
                root.nametowidget('.virhe').destroy()  
            except:
                pass
            for i in range(len(decompressed_tasks[currentTaskIndex]["answ"])):
                var = tk.BooleanVar()
                ucheck_vars.append(var)
                cb = tk.Checkbutton(cftcbframe, text=decompressed_tasks[currentTaskIndex]["answ"][i]["text"], variable=var)
                cb.pack(anchor="w")

    else:
        tftp.configure(state="disabled")
        tk.Label(root, text="Kaikki tehtävät suoritettu! Aika: {:.2f} sekuntia".format(time.time() - starttime)).pack(pady=10)
        tk.Label(root, text="Vihjeet käytetty: {}, virheet: {}".format(hintsUsed, 0)).pack(pady=10)
        print("No more tasks available.")
        task_frame_c.pack_forget()
        task_frame_t.pack_forget()

def save_task(task_text):
    global errors
    if decompressed_tasks[currentTaskIndex]["type"] == 0:
        if taskc.check_task(decompressed_tasks[currentTaskIndex], task_text):
            next_task()
        else:
            errors+=1
            toggle()
    elif decompressed_tasks[currentTaskIndex]["type"] == 1:
        # For checkbox tasks, we need to get the selected checkboxes from the user input
        if taskc.check_task(decompressed_tasks[currentTaskIndex], ucheck_vars):
            next_task()
        else:
            errors+=1
            toggle()

##MAIN WINDOW##
root = tk.Tk()
root.configure(bg="black")
root.title("UPG v:b1.0")
root.geometry("800x600")

#initial frame
def show_task_frame():
    start_frame.pack_forget()
    tftp.configure(state="normal")
    
    next_task()
start_frame = tk.Frame(root)
start_frame.pack(expand=True)
tk.Button(root, text="Näytä vihje", command=lambda: showhint()).pack(pady=10)
tk.Button(start_frame, text="Aloita", command=lambda: show_task_frame()).pack(pady=20)
tftp=tk.Button(root, text="Tallenna", state="disabled", command=lambda: save_task(tftb.get("1.0", tk.END) if decompressed_tasks[currentTaskIndex]["type"] == 0 else ucheck_vars))
tftp.pack(pady=10)
#task frame - text input mode
task_frame_t = tk.Frame(root)
tftl=tk.Label(task_frame_t, text="Tehtävä# : Nimi", font=("Arial", 16))
tftl.pack(pady=10)
tftk=tk.Label(task_frame_t, text="Kuvaus", font=("Arial", 16))
tftk.pack(pady=10)
tftb=tk.Text(task_frame_t, height=10, width=50)
tftb.pack(pady=10)


#task frame - checkbox mode
ucheck_vars = []#true/false list for checkboxes
task_frame_c = tk.Frame(root)
cftl=tk.Label(task_frame_c, text="Tehtävä# : Nimi", font=("Arial", 16))
cftl.pack(pady=10)
cftk=tk.Label(task_frame_c, text="Kuvaus", font=("Arial", 16))
cftk.pack(pady=10)
cftcbframe=tk.Frame(task_frame_c)
cftcbframe.pack(pady=10)
#dont generate checkboxes yet, will be generated when task is loaded

##-----------##

##FS DECODE##
f = open("fs.txt", "rb")
data = f.read()
f.close()
split_data = data.split(b"|", 1)
key = split_data[0]
dcFS = crypting.decrypt(split_data[1], key)
##---------##

decompressed_tasks = parse_tasks(dcFS.decode())

#Debug, disable please uwu😟
if False:
    print(f"Loaded {len(decompressed_tasks)} tasks from fs.txt")
    for i, task in enumerate(decompressed_tasks):
        print(f"Task {i}: {task}")
starttime=time.time()
tk.mainloop()
