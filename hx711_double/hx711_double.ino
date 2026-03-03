#include "HX711.h"
#include <string.h>



const int scaleOne_Data = 9;
const int scaleOne_CLK = 8;

const int scaleTwo_Data = 7;
const int scaleTwo_CLK = 6;

const int scaleThree_Data = 2;
const int scaleThree_CLK = 3;


const int scaleFour_Data = 4;
const int scaleFour_CLK = 5;

const double scaleOneMultiplier = 0.000047938;
//const double scaleTwoMultiplier = 0.000047938;

HX711 scaleOne;
HX711 scaleTwo;
HX711 scaleThree;
HX711 scaleFour;

float calibration_factor = 1.0; 

void setup() {
  Serial.begin(115200);
  Serial.println("Initializing scales...");

  scaleOne.begin(scaleOne_Data, scaleOne_CLK);
  scaleTwo.begin(scaleTwo_Data, scaleTwo_CLK);
  scaleThree.begin(scaleThree_Data, scaleThree_CLK);
  scaleFour.begin(scaleFour_Data, scaleFour_CLK);





//zero
  scaleOne.set_scale(21099);//21099
  scaleTwo.set_scale(21099);
  scaleThree.set_scale(21099);
  scaleFour.set_scale(21099);
  


  Serial.println("Zeroing scale, remove all weight.");
  delay(30); 
  scaleOne.tare(10);
  scaleTwo.tare(10);
  scaleThree.tare(10);
  scaleFour.tare(10);
  Serial.println("test");

  Serial.println("scales zeroed.");

  Serial.println("place");
  delay(3000);

  Serial.println(scaleOne.get_units(10));
  //Serial.println(scaleTwo.get_units(10));

}

void loop() {
  
  //scaleOne.set_scale(calibration_factor);
  //scaleTwo.set_scale(calibration_factor);

  //calculate average over 5 values 
  float scaleOne_weight = scaleOne.get_units(5);
  float scaleTwo_weight = scaleTwo.get_units(5);
  float scaleThree_weight = scaleThree.get_units(5);
  float scaleFour_weight = scaleFour.get_units(5);
  

  Serial.print("A");
  Serial.print(scaleOne_weight, 2);
  
  Serial.print("B");
  Serial.print(scaleTwo_weight, 2);

  
  Serial.print("C");
  Serial.print(scaleThree_weight, 2);
 
  Serial.print("D");
  Serial.print(scaleFour_weight, 2);
 
  
  Serial.println(" ");


//calibration code   //Serial.println(scaleOne.get_units(10));
  //Serial.println(scaleTwo.get_units(10));



}