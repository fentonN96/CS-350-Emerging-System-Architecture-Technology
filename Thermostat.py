#
# Thermostat - This is the Python code used to demonstrate
# the functionality of the thermostat that we have prototyped throughout
# the course.
#
# This code works with the test circuit that was built for module 7.
#
# Functionality:
#
# The thermostat has three states: off, heat, cool
#
# The lights will represent the state that the thermostat is in.
#
# If the thermostat is set to off, the lights will both be off.
#
# If the thermostat is set to heat, the Red LED will be fading in
# and out if the current temperature is blow the set temperature;
# otherwise, the Red LED will be on solid.
#
# If the thermostat is set to cool, the Blue LED will be fading in
# and out if the current temperature is above the set temperature;
# otherwise, the Blue LED will be on solid.
#
# One button will cycle through the three states of the thermostat.
#
# One button will raise the setpoint by a degree.
#
# One button will lower the setpoint by a degree.
#
# The LCD display will display the date and time on one line and
# alternate the second line between the current temperature and
# the state of the thermostat along with its set temperature.
#
# The Thermostat will send a status update to the TemperatureServer
# over the serial port every 30 seconds in a comma delimited string
# including the state of the thermostat, the current temperature
# in degrees Fahrenheit, and the setpoint of the thermostat.
#
#------------------------------------------------------------------
# Change History
#------------------------------------------------------------------
# Version   |   Description
#------------------------------------------------------------------
#    1          Initial Development
#------------------------------------------------------------------

##
## Import necessary to provide timing in the main loop
##
from time import sleep
from datetime import datetime

##
## Imports required to allow us to build a fully functional state machine
##
from statemachine import StateMachine, State

##
## Imports necessary to provide connectivity to the
## thermostat sensor and the I2C bus
##
import board
import adafruit_ahtx0

##
## These are the packages that we need to pull in so that we can work
## with the GPIO interface on the Raspberry Pi board and work with
## the 16x2 LCD display
##
# import board - already imported for I2C connectivity
import digitalio
import adafruit_character_lcd.character_lcd as characterlcd

## This imports the Python serial package to handle communications over the
## Raspberry Pi's serial port.
import serial

##
## Imports required to handle our Button, and our PWMLED devices
##
from gpiozero import Button, PWMLED

##
## This package is necessary so that we can delegate the blinking
## lights to their own thread so that more work can be done at the
## same time
##
from threading import Thread

##
## This is needed to get coherent matching of temperatures.
##
from math import floor

##
## DEBUG flag - boolean value to indicate whether or not to print
## status messages on the console of the program
##
DEBUG = True

##
## Create an I2C instance so that we can communicate with
## devices on the I2C bus.
##
i2c = board.I2C()

##
## Initialize our Temperature and Humidity sensor
##
thSensor = adafruit_ahtx0.AHTx0(i2c)

##
## Initialize our serial connection
##
## Because we imported the entire package instead of just importing Serial and
## some of the other flags from the serial package, we need to reference those
## objects with dot notation.
##
## e.g. ser = serial.Serial
##
ser = serial.Serial(
        port='/dev/ttyS0', # This would be /dev/ttyAM0 prior to Raspberry Pi 3
        baudrate = 115200, # This sets the speed of the serial interface in
                           # bits/second
        parity=serial.PARITY_NONE,      # Disable parity
        stopbits=serial.STOPBITS_ONE,   # Serial protocol will use one stop bit
        bytesize=serial.EIGHTBITS,      # We are using 8-bit bytes
        timeout=1          # Configure a 1-second timeout
)

##
## Our two LEDs, utilizing GPIO 18, and GPIO 23
##
redLight = PWMLED(18)
blueLight = PWMLED(23)


##
## ManagedDisplay - Class intended to manage the 16x2
## Display
##
## This code is largely taken from the work done in module 4, and
## converted into a class so that we can more easily consume the
## operational capabilities.
##
class ManagedDisplay():
    ##
    ## Class Initialization method to setup the display
    ##
    def __init__(self):
        ##
        ## Setup the six GPIO lines to communicate with the display.
        ## This leverages the digitalio class to handle digital
        ## outputs on the GPIO lines. There is also an analagous
        ## class for analog IO.
        ##
        ## You need to make sure that the port mappings match the
        ## physical wiring of the display interface to the
        ## GPIO interface.
        ##
        ## compatible with all versions of RPI as of Jan. 2019
        ##
        self.lcd_rs = digitalio.DigitalInOut(board.D17)
        self.lcd_en = digitalio.DigitalInOut(board.D27)
        self.lcd_d4 = digitalio.DigitalInOut(board.D5)
        self.lcd_d5 = digitalio.DigitalInOut(board.D6)
        self.lcd_d6 = digitalio.DigitalInOut(board.D13)
        self.lcd_d7 = digitalio.DigitalInOut(board.D26)

        # Modify this if you have a different sized character LCD
        self.lcd_columns = 16
        self.lcd_rows = 2

        # Initialise the lcd class
        self.lcd = characterlcd.Character_LCD_Mono(self.lcd_rs, self.lcd_en,
                    self.lcd_d4, self.lcd_d5, self.lcd_d6, self.lcd_d7,
                    self.lcd_columns, self.lcd_rows)

        # wipe LCD screen before we start
        self.lcd.clear()

    ##
    ## cleanupDisplay - Method used to cleanup the digitalIO lines that
    ## are used to run the display.
    ##
    def cleanupDisplay(self):
        # Clear the LCD first - otherwise we won't be abe to update it.
        self.lcd.clear()
        self.lcd_rs.deinit()
        self.lcd_en.deinit()
        self.lcd_d4.deinit()
        self.lcd_d5.deinit()
        self.lcd_d6.deinit()
        self.lcd_d7.deinit()

    ##
    ## clear - Convenience method used to clear the display
    ##
    def clear(self):
        self.lcd.clear()

    ##
    ## updateScreen - Convenience method used to update the message.
    ##
    def updateScreen(self, message):
        self.lcd.clear()
        self.lcd.message = message

    ## End class ManagedDisplay definition

##
## Initialize our display
##
screen = ManagedDisplay()

##
## TemperatureMachine - This is our StateMachine implementation class.
## The purpose of this state machine is to manage the three states
## handled by our thermostat:
##
##  off
##  heat
##  cool
##
##
class TemperatureMachine(StateMachine):
    "A state machine designed to manage our thermostat"

    ##
    ## Define the three states for our machine.
    ##
    ##  off - nothing lit up
    ##  red - only red LED fading in and out
    ##  blue - only blue LED fading in and out
    ##
    off = State(initial = True)
    heat = State()
    cool = State()

    ##
    ## Default temperature setPoint is 72 degrees Fahrenheit
    ##
    setPoint = 72

    ##
    ## cycle - event that provides the state machine behavior
    ## of transitioning between the three states of our
    ## thermostat
    ##
    cycle = (
        off.to(heat) |
        heat.to(cool) |
        cool.to(off)
    )
#___________________________________________________________________________________
    ##
    ## on_enter_heat - Action performed when the state machine transitions
    ## into the 'heat' state
    ## Note: STATE MACHINE TRANSITIONS
    def on_enter_heat(self):
        ##
        ## When the user switches the thermostat to Heat mode, this updates the
        ## LED behavior; checks the current temp and decides if heating is needed
        ## (triggers the red LED fade), or temp is already reached (red LED solid).
        self.updateLights()

        if(DEBUG):
            print("* Changing state to heat")

    ##
    ## on_exit_heat - Action performed when the statemachine transitions
    ## out of the 'heat' state.
    ##
    def on_exit_heat(self):
        ##
        ## Exiting heat mode, the red LED needs to turn off completely.
        redLight.off()

    ##
    ## on_enter_cool - Action performed when the state machine transitions
    ## into the 'cool' state
    ##
    def on_enter_cool(self):
        ##
        ##Turning on Cool mode lets it decide if it needs cooling (Blue LED fade)
        ## or temp is already reached and does not need it (solid blue LED).
        self.updateLights()

        if(DEBUG):
            print("* Changing state to cool")

    ##
    ## on_exit_cool - Action performed when the statemachine transitions
    ## out of the 'cool' state.
    ##
    def on_exit_cool(self):
        ##
        ##When turning off cool mode, the blue LED turns off completely.
        blueLight.off()

    ##
    ## on_enter_off - Action performed when the state machine transitions
    ## into the 'off' state
    ##
    def on_enter_off(self):
        ##
        ## The off mode for the thermostat means it is neither heating or
        ## cooling; both LEDs need to be off to show system is idle.
        redLight.off()
        blueLight.off()

        if(DEBUG):
            print("* Changing state to off")
#__________________________________________________________________________________
    ##
    ## processTempStateButton - Utility method used to send events to the
    ## state machine. This is triggered by the button_pressed event
    ## handler for our first button
    ## Note: BUTTON ACTIONS (for the yellow, red, and blue buttons)

    # Red button (middle) for the Toggle thermostat mode
    def processTempStateButton(self):
        # cycles through OFF to HEAT to COOL (main mode selector).
        if(DEBUG):
            print("Cycling Temperature State")

        ## Move to the next state in the cycle.
        self.cycle()

        # This is able to update the LEDs when there is a new mode activated and match.
        self.updateLights()

    ##
    ## processTempIncButton - Utility method used to update the
    ## setPoint for the temperature. This will increase the setPoint
    ## by a single degree. This is triggered by the button_pressed event
    ## handler for our second button

    # Yellow button (left) to increase set point (want it warmer)
    def processTempIncButton(self):
        if(DEBUG):
            print("Increasing Set Point")

        self.setPoint += 1

        # when the set point changes, it needs to update the LEDs
        self.updateLights()

    ##
    ## processTempDecButton - Utility method used to update the
    ## setPoint for the temperature. This will decrease the setPoint
    ## by a single degree. This is triggered by the button_pressed event
    ## handler for our third button

    ## Blue button (right) to decrease set point (want it colder)
    def processTempDecButton(self):
        if(DEBUG):
            print("Decreasing Set Point")

        self.setPoint -= 1

        # set point has changed, so update the LEDs
        self.updateLights()
#_________________________________________________________________________
    ##
    ## updateLights - Utility method to update the LED indicators on the
    ## Thermostat
    ## CORE Thermostat behavior (LED Heating/Cooling)
    ## Here is where it decides whether it needs a temp change (LED fade) or does
    ## not need to change (LED solid).

    def updateLights(self):
        ## Make sure we are comparing temperatires in the correct scale
        # Note: convert temp to whole number Fahreheit. floor() keeps the display
        #       consistent and avoids flickering that is caused by a tiny decimal
        #       change.
        temp = floor(self.getFahrenheit())

        # Resets LEDS before applying the new behavior.
        redLight.off()
        blueLight.off()

        ## Verify values for debug purposes
        if(DEBUG):
            print(f"State: {self.current_state.id}")
            print(f"SetPoint: {self.setPoint}")
            print(f"Temp: {temp}")

        # Determine visual identifiers

        ## When in OFF mode, no LEDS.
        ## And it will no be controlling the temp.
        if self.current_state.id == "off":
             redLight.off()
             blueLight.off()
             return

        # Heat mode function (logic)
        if self.current_state.id == "heat":
             if temp < self.setPoint:   # if less then set temp, heat needed (fade red light).
                redLight.pulse(fade_in_time=1, fade_out_time=1) #fading shows users its 'actively heating'.
             else:
                redLight.on()   # triggers a solid red LED when temp is at or above the set point.
                                # Lets user know temp has been reached.
             return

        # Cool mode function (logic)
        if self.current_state.id == "cool":
             if temp > self.setPoint:  # if more than set temp, cooling is needed (fade blue light).
                 blueLight.pulse(fade_in_time=1, fade_out_time=1) # fading shows users its 'actively cooling'.
             else:
                blueLight.on()  # Does a solid blue LED when temp is at or below the set point.

             return
#________________________________________________


    ##
    ## run - kickoff the display management functionality of the thermostat
    ##
    def run(self):
        myThread = Thread(target=self.manageMyDisplay)
        myThread.start()

    ##
    ## Get the temperature in Fahrenheit
    ##
    def getFahrenheit(self):
        try:
            t = thSensor.temperature  #try reading from the AHT20 sensor
        except Exception as e:
        # If the sensor glitches, use a safe fallback value which prevents
        # the display thread from crashing.
            if(DEBUG):
                print("Sensor read failed, using fallback temperature.", e)
            t = 72

        return (((9/5) * t) + 32)

    ##
    ##  Configure output string for the Thermostat Server
    ##  UART Output (the data to the thermostat is sent to the server every 30 sec).
    def setupSerialOutput(self):
        ##
        ## For the server communication I will need to build a comma-delimited
        ## string. Reason is TemperatureServer expects a specific format which is
        ## state, current_temp, set_point.
        ## Example output: heat, 71, 72
        temp = floor(self.getFahrenheit())
        output = f"{self.current_state.id},{temp},{self.setPoint}"
        return output
#________________________________________

    ## Continue display output
    endDisplay = False

    ##
    ## This function is designed to manage the LCD Display
    ## Note: Line 1 will be the date/time
    ##       Line 2 will be the alternating  info
    ## gives user real-time feedback
    def manageMyDisplay(self):
        # counter tracks how many sec have passed and a
        # UART requirement.
        counter = 1
        # controls the alternating 2nd line on the LCD and will switch
        # between showing temp and state/set point.
        altCounter = 1

        #loop runs till program ends; updates the LCD every sec and
        # handles UART output timing.
        while not self.endDisplay:
            ## Only display if the DEBUG flag is set
            if(DEBUG):
                print("Processing Display Info...")

            ## Grab the current time and date from the Raspberry Pi.
            current_time = datetime.now()

 ###################################################
 ##          Setup display line 1 (date + time)   ##
 ###################################################
            ## Reason being is that the thermostat needs to show current time.
            lcd_line_1 = current_time.strftime("%m/%d %H:%M") + "\n"

 ###################################################
 ##           ## Setup Display Line 2             ##
 ###################################################
            ## Alternate second line every 5 sec, keeps the display from being
            ## cluttered and show more info.
            ## Example: first 5 sec will show current temp.
            ##          next 5 sec will show current state and set point.
            ## similiar to a real thermostats that rotates temp and mode.
            if(altCounter < 6):
                ##show current temp in Fahrenheit
                ##have floor() for number stability and avoid flickering decimals.
                temp = floor(self.getFahrenheit())
                lcd_line_2 = f"Temp: {temp}F"
                altCounter = altCounter + 1

            else:
                ##Show current thermostat mode (off/heat/cool) and set point.
                lcd_line_2 = f"{self.current_state.id} {self.setPoint}F"
                altCounter = altCounter + 1


                if(altCounter >= 11):
                    # Run the routine to update the lights every 10 seconds
                    # to keep operations smooth.
                    # Reason is LED fading uses background threads and the LEDs
                        # sometimes get stck if the temp changes; refreshing keeps
                        # thermostat visually accurate.
                    self.updateLights()
                    altCounter = 1



            ## Update Display with both line 1 and line 2 (send to LCD)
            screen.updateScreen(lcd_line_1 + lcd_line_2)



            ## Update server every 30 seconds (simulates cloud communication).
            ## UART OUPUT that expects a comma-dlimited string: state, temp. setPoint.
            ## Remember example: heat, 71, 72
            if(DEBUG):
               print(f"Counter: {counter}")

            if((counter % 30) == 0):
                ##send the formatted string over UART
                ## Note: setupSerialOutput() builds it correct.
                ser.write(self.setupSerialOutput().encode())

                # Reset counter after sending.
                counter = 1
            else:
                # increment counter each sec.
                counter = counter + 1
            # wait 1 sec before updating again.
            sleep(1)

        ## Cleanup display
        ## when user uses CTRL+C, the display loop ends cleanly.
        screen.cleanupDisplay()

    ## End class TemperatureMachine definition
#_____________________________________________________________________

##
## Setup our State Machine
##
tsm = TemperatureMachine()
tsm.run()


##
## Configure our green button to use GPIO 24 and to execute
## the method to cycle the thermostat when pressed.
##
greenButton = Button(24)
## Need this line so the user controls the thermostat mode.
greenButton.when_pressed = tsm.processTempStateButton

##
## Configure our Red button to use GPIO 25 and to execute
## the function to increase the setpoint by a degree.
##
redButton = Button(25)
## Let's user tell the thermostat 'I want it warmer' and after
## that it updates the set point and refreshes the LED behavior.
redButton.when_pressed = tsm.processTempIncButton

##
## Configure our Blue button to use GPIO 12 and to execute
## the function to decrease the setpoint by a degree.
##
blueButton = Button(12)
## Let's user tell the thermostat 'I want it colder' and after
## that it updats the set point and refreshes the LED behavior.
blueButton.when_pressed = tsm.processTempDecButton

##
## Setup loop variable
##
repeat = True

##
## Repeat until the user creates a keyboard interrupt (CTRL-C)
##
while repeat:
    try:
        ## wait
        sleep(30)

    except KeyboardInterrupt:
        ## Catch the keyboard interrupt (CTRL-C) and exit cleanly
        ## we do not need to manually clean up the GPIO pins, the
        ## gpiozero library handles that process.
        print("Cleaning up. Exiting...")

        ## Stop the loop
        repeat = False

        ## Close down the display
        tsm.endDisplay = True
        sleep(1)
