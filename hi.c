#include<stdio.h>
#include<cs50.h>

int main(void)
{
    string n = get_string("hey what's your name? ");
    printf("nice to meet you %s !\n", n);
}