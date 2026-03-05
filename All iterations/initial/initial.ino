#include <string.h>

int scaleFac = 1;
void setup() {
  // put your setup code here, to run once:
  Serial.begin(9600);
  analogReference(INTERNAL);
  delay(2000); // time to release load / set pot to zero
}

void loop() {
  // put your main code here, to run repeatedly:
  
  int sensorValueA = analogRead(A0);
  int sensorValueB  = analogRead(A1);
  int sensorValueC  = analogRead(A2);
  int sensorValueD  = analogRead(A3);



  Serial.println("A" + (String)sensorValueA);
  //Serial.println("B" + (String)sensorValueB);
  //Serial.println("C" + (String)sensorValueC);
  //Serial.println("D" + (String)sensorValueD);
  delay(100);

}
