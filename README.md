# CS-350-Emerging-System-Architecture-Technology

# Summary and what problem it was solving. 
  - Building a functional embedded thermostat using a Raspberry Pi.
  - I gained experience using the same concepts from class and am now able to apply them in real embedded devices (sensors, IoT controllers, etc.). I will say that this course has given me a better understanding of how hardware and software work together (past classes only had visual but not physical hardware). The main issue it solved was creating a real-time controller that could read sensor input and react; using GPIO, timers, and a state machine. 

# What particularly went well?
  - Throughout the whole project, I was able to follow the guidelines from each module and had to do multiple troubleshooting sessions, which I did well at overcoming the breadboard, location of GPIO pins, and the number of wires. In addition, the separated sections provided by the module helped significantly with how the code was laid out and gave the idea of what to put there (time loops, time machine, etc.). I was also more aware of what key situations to look out for if parts of the equipment or computer would not work (pinpoint errors on the monitor on what the Raspberry displays, LEDs not responding or mix up, LCD has no words printed, and so much more; helped me on what to look for and would figure out how to fix it). 
    
# What improvements do I need to make
  - Be better at reading hardware documentation and being able to memorize the hardware parts to make the building process easier. In addition, I was stuck on a specific part where my system kept crashing, and then I realized I did not input enough timers to give it a moment to rest. My main loop was going as fast as possible with no pause, which had caused the CPU to overload and the process to crash. Even my UART froze and stopped printing(UART couldn't keep up), while my LCD did not even show up (LCD needed time to process updates/characters), and LEDs fading acted weird(PWM timing was not stable). I need to make improvements on my troubleshooting skills on what to look out for, especially reasons why the system was crashing. 
    
# What tools and/or resources are being added to my support network?
  - Raspberry Pi documentation
  - GPIO and UART reference guides
  - Instructor feedback
  - Embedded system tutorials
  - Keeping notes and class resources in my personal reference library to go back and revisit hardware and timing interactions in real embedded systems.

# What skills from this project will be particularly transferable to other projects and/or course of work?
  - handling UART communication
  - using timers and real-time behavior
  - designing the state machine
  - managing interrupts and race conditions
  - knowledge of GPIO and hardware control

  - This can be applied to other work such as robotics, IoT, microcontroller programming, etc. For future courses, this can help include hardware, embedded systems, or low-level programming.
    
# How did you make this project maintainable, readable, and adaptable?
  - I follow the guidelines, look at instructor feedback, and do the information one step at a time. I add comments to each important section of code so that I know why the function is there and how it processes it. This project is surprisingly adaptable since each component is modular and can be replaced/expanded without rewriting the entire system; can also add new features later, like Wi-Fi reporting or additional sensors.
    
